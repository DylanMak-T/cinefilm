#include "film.hpp"
#include "mesh.hpp"
#include <fstream>
#include <memory>

namespace {
constexpr float nearPlane=.05f, farPlane=100000, projectionQ=farPlane/(farPlane-nearPlane);
// World axes point right, down and forward. t is normalized shot time.
struct Camera {
    V3 pos;
    Mat view,vp;
    V3 lift(V2 xy,float depth,const Config& c) const {
        V4 p={(xy.x-.5f)*c.width*depth/c.focal,(xy.y-.5f)*c.height*depth/c.focal,depth,0};
        return pos+simd_mul(simd_transpose(view),p).xyz;
    }
};
Camera camera(const Config& c,float t,bool vehicle=false) {
    // A single global ease preserves continuous velocity at intermediate keys.
    float s=sat(t);
    s+=c.ease*(s*s*(3-2*s)-s);
    const auto& keys=vehicle?c.vehicleKeys:c.keys;
    size_t j=1;
    while(j+1<keys.size() && keys[j].t<s) j++;
    const Key &a=keys[j-1], &b=keys[j];
    const Key &pre=keys[j>1?j-2:0], &next=keys[std::min(j+1,keys.size()-1)];
    float dt=b.t-a.t, u=(s-a.t)/dt;
    auto hermite=[&](V3 Key::*field) {
        V3 left=(b.*field-pre.*field)*(dt/(b.t-pre.t));
        V3 right=(next.*field-a.*field)*(dt/(next.t-a.t));
        return a.*field+(b.*field-a.*field)*(u*u*(3-2*u))+
               left*(u*(u-1)*(u-1))+right*(u*u*(u-1));
    };
    V3 p=hermite(&Key::pos), angles=hermite(&Key::angle)*(float(M_PI)/180.f);
    float yaw=angles.x,pitch=angles.y,roll=angles.z;
    V3 f={sinf(yaw)*cosf(pitch),sinf(pitch),cosf(yaw)*cosf(pitch)};
    V3 r={cosf(yaw),0,-sinf(yaw)}, down=simd_cross(f,r);
    V3 R=r*cosf(roll)+down*sinf(roll), D=down*cosf(roll)-r*sinf(roll);
    Mat view=simd_matrix(V4{R.x,D.x,f.x,0},V4{R.y,D.y,f.y,0},V4{R.z,D.z,f.z,0},
                         V4{-simd_dot(R,p),-simd_dot(D,p),-simd_dot(f,p),1});
    Mat projection=simd_matrix(V4{2*c.focal/c.width,0,0,0},V4{0,-2*c.focal/c.height,0,0},
                               V4{0,0,projectionQ,1},V4{0,0,-nearPlane*projectionQ,0});
    return {p,view,simd_mul(projection,view)};
}

float depthAt(const Layer& l,V2 uv,const Image* map) {
    // On a planar surface reciprocal depth is affine in the anchor image.
    float depth=1+simd_dot(l.slope,uv-.5f);
    if(map) depth+=l.relief*(.5f-map->get(uv.x*(map->w-1),uv.y*(map->h-1)).r/255.f);
    if(depth<=0) throw std::runtime_error("Nonpositive mesh depth in "+l.id);
    return l.inverse ? l.z/depth : l.z*depth;
}
}

Uniform uniform(const Config& c,float t,int frame,int pass,int samples) {
    auto cam=camera(c,t);
    auto env=c.env;
    env.wind.z=(c.startFrame+t*(c.frames-1))/c.fps;
    return {cam.vp,{sat(t),float(frame),float(pass),float(samples)},c.grade,
            {float(c.width),float(c.height),projectionQ,0},
            c.vehicleKeys.empty()?matrix_identity_float4x4:camera(c,t,true).vp,
            simd_make_float4(cam.pos,float(c.points.size())),simd_make_float4(c.keyDirection,0),env};
}

vector<Draw> geometry(const Config& c) {
    vector<Draw> draws;
    for(const auto& l:c.layers) {
        auto pin=camera(c,l.at,l.vehicle);
        Draw d;
        d.texture=l.file;
        d.reflection=l.reflection;
        d.effect=l.effect;
        d.tint=simd_make_float4(l.tint,l.opacity);
        float blur=l.screen?0:c.defocus*fabsf(1/l.z-1/c.focus)*std::max(c.width,c.height)/1920;
        d.material={l.screen?1.f:(l.vehicle?2.f:0.f),blur,l.endOpacity,l.roughness};
        if(!l.mesh.empty()){
            loadMesh(l,d);
            draws.push_back(std::move(d));
            continue;
        }
        std::unique_ptr<Image> map;
        if(!l.map.empty()) map=std::make_unique<Image>("assets/"+l.map);
        int n=l.grid ? l.grid : map?96:(l.slope.x||l.slope.y?32:1);
        if(l.effect.x==3) n=std::max(n,16);
        for(int y=0;y<=n;y++) for(int x=0;x<=n;x++) {
            V2 uv={float(x)/n,float(y)/n};
            V2 xy=l.rect.xy+uv*l.rect.zw;
            V3 world;
            if(l.effect.x==1) world={l.surface.x+uv.x*l.surface.z,c.env.water.x,
                                      l.surface.y+(1-uv.y)*l.surface.w};
            else world=l.screen?V3{2*xy.x-1,1-2*xy.y,0}:pin.lift(xy,depthAt(l,uv,map.get()),c);
            uint32_t k=uint32_t(d.vertices.size()), stride=uint32_t(n+1);
            d.vertices.push_back({simd_make_float4(world,1),{uv.x,uv.y,l.fade.x,l.fade.y}});
            if(x&&y) d.indices.insert(d.indices.end(),{k-stride-1,k-stride,k,k-stride-1,k,k-1});
        }
        draws.push_back(std::move(d));
    }
    return draws;
}

// Projection alone cannot indicate whether another object hides the feature.
void calibrate(const Config& c,const string& path) {
    std::ofstream out(path);
    if(!out) throw std::runtime_error("Unable to write projection diagnostics");
    out<<"frame,id,x_px,y_px\n";
    for(const auto& l:c.layers) {
        V2 point=l.rect.xy+l.track*l.rect.zw;
        std::unique_ptr<Image> map;
        if(l.hasTrack && !l.map.empty()) map=std::make_unique<Image>("assets/"+l.map);
        float z=l.hasTrack ? depthAt(l,l.track,map.get()) : l.z;
        V3 p=camera(c,l.at,l.vehicle).lift(point,z,c);
        if(!l.mesh.empty()) p=l.trackWorld;
        if(l.effect.x==1) p={l.surface.x+l.track.x*l.surface.z,c.env.water.x,
                             l.surface.y+(1-l.track.y)*l.surface.w};
        for(int i=0;i<c.frames;i++){
            auto cam=camera(c,float(i)/(c.frames-1),l.vehicle);
            V4 q=simd_mul(cam.vp,simd_make_float4(p,1));
            if(!l.screen && q.w<=.05f) throw std::runtime_error("Camera crosses "+l.id);
            V2 s=l.screen?point:.5f+V2{q.x,-q.y}*(.5f/q.w);
            out<<i<<','<<l.id<<','<<s.x*c.width<<','<<s.y*c.height<<'\n';
        }
    }
}
