#include <metal_stdlib>
using namespace metal;

struct Uniform {
    float4x4 vp;
    float4 timing,grade,output;
    float4x4 vehicleVP;
    float4 eye,key;
#ifdef CINEFILM_WORLD
    Environment env;
#endif
};
struct Vertex {float4 world, uv;};
struct Layer {float4 tint,material,effect;};
struct Raster {
    float4 position [[position]];
    float4 uv;
#if defined(CINEFILM_HIGH) || defined(CINEFILM_WORLD)
    float3 world;
#endif
#ifdef CINEFILM_WORLD
    float2 slope;
#endif
};
#ifdef CINEFILM_HIGH
struct PlateOut {float4 color [[color(0)]], coverage [[color(1)]];};
#else
using PlateOut = float4;
#endif
constexpr sampler optics(coord::normalized, address::clamp_to_edge, filter::linear, mip_filter::linear);

float luma(float3 col){return dot(col,float3(.2126,.7152,.0722));}
float hash(float2 p){
    float3 q=fract(p.xyx*float3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
vertex Raster project(uint i [[vertex_id]],device const Vertex* vertices [[buffer(0)]],
                      constant Uniform& u [[buffer(1)]],constant Layer& layer [[buffer(2)]]){
    Vertex v=vertices[i];
#ifdef CINEFILM_WORLD
    float2 slope=0;
    v.world.xyz=moveWorld(v.world.xyz,v.uv.xy,layer.effect,u.env,slope);
#endif
    float4 p=v.world;
    if(layer.material.x==0.f) p=u.vp*p;
    if(layer.material.x==2.f){
        p=u.vehicleVP*p;
        // Interior planes are sorted locally and composited over the exterior.
        p.z=0;
    }
#ifdef CINEFILM_WORLD
    return {p, v.uv, v.world.xyz, slope};
#elif defined(CINEFILM_HIGH)
    return {p, v.uv, v.world.xyz};
#else
    return {p, v.uv};
#endif
}

fragment PlateOut plate(Raster in [[stage_in]],texture2d<float> img [[texture(0)]],
#ifdef CINEFILM_WORLD
                      texture2d<float> panorama [[texture(2)]],
#endif
#ifdef CINEFILM_HIGH
                      texture2d<float> relief [[texture(1)]], device const PointLight* lights [[buffer(3)]],
#endif
                      constant Uniform& u [[buffer(1)]],constant Layer& layer [[buffer(2)]]){
    float2 uv=in.uv.xy;
    float4 tex=img.sample(optics,uv);
    float radius=layer.material.y;
    if(radius>.5f){
        float2 dx=dfdx(uv)*radius,dy=dfdy(uv)*radius;
        float2 size=float2(img.get_width(),img.get_height());
        float lod=log2(max(1.f,.67f*max(length(dx*size),length(dy*size))));
        tex=.25f*img.sample(optics,uv,level(lod));
        for(int i=0;i<6;i++){
            float angle=1.04719755f*i;
            tex+=.125f*img.sample(optics,uv+.63f*(cos(angle)*dx+sin(angle)*dy),level(lod));
        }
    }
    float opacity=mix(layer.tint.w,layer.material.z,smoothstep(in.uv.z,in.uv.w,u.timing.x));
#ifdef CINEFILM_HIGH
    float rough=layer.material.w;
    if(rough>0.f){
        float4 info=relief.sample(optics,uv,bias(log2(max(1.f,radius))));
        float3 base=tex.rgb/max(tex.a,.001f);
        float3 lit=relight(base,in.world,uv,u.eye,u.key.xyz,info,rough,lights);
        tex.rgb=mix(tex.rgb,lit*tex.a,smoothstep(.55f,.98f,tex.a));
    }
#endif
#ifdef CINEFILM_WORLD
    if(layer.effect.x==1.f)
        tex.rgb=waterLight(tex.rgb,tex.a,in.world,u.eye.xyz,in.slope,u.env,panorama,layer.effect.z>0.f);
    if(layer.material.x==0.f && u.env.sky.w>0.f)
        tex.rgb=mix(u.env.sky.rgb*tex.a,tex.rgb,exp(-u.env.sky.w*distance(in.world,u.eye.xyz)));
#endif
#ifdef CINEFILM_HIGH
    float alpha=tex.a*opacity;
    if(alpha<.001f)discard_fragment();
    // World layers replace depth. Vehicle and screen overlays only attenuate contact.
    float weight=rough>0.f?smoothstep(.25f,.96f,alpha):0.f;
    return {float4(tex.rgb*layer.tint.rgb,tex.a)*opacity,
            float4(weight,0,0,layer.material.x==0.f?1.f:alpha)};
#else
    if(tex.a*opacity<.001f)discard_fragment();
    return float4(tex.rgb*layer.tint.rgb,tex.a)*opacity;
#endif
}

kernel void integrate(texture2d<float,access::sample> image [[texture(0)]],
                      texture2d<half,access::read_write> accum [[texture(1)]],
#ifdef CINEFILM_HIGH
                      depth2d<float,access::read> depths [[texture(2)]],
                      texture2d<float,access::read> coverage [[texture(3)]],
#endif
                      constant Uniform& u [[buffer(0)]],uint2 p [[thread_position_in_grid]]){
    float2 xy=(float2(p)+.5)/u.output.xy;
    float4 val=image.sample(optics,xy,level(0));
#ifdef CINEFILM_HIGH
    val.rgb*=contact(depths,coverage,xy,u.output.z);
#endif
    float4 prev=u.timing.z>0?float4(accum.read(p)):float4(0);
    accum.write(half4(prev+val/u.timing.w),p);
}


kernel void glare(texture2d<float> source [[texture(0)]],
                  texture2d<half,access::write> result [[texture(1)]],
                  constant uint& axis [[buffer(0)]],uint2 tid [[thread_position_in_grid]]){
    float2 uv=(float2(tid)+.5)/float2(result.get_width(),result.get_height());
    float2 d=(axis==0?float2(1.f/result.get_width(),0):float2(0,1.f/result.get_height()));
    float3 c=0;
    float total=0;
    for(int i=-6;i<=6;i++){
        float w=exp2(-.128f*i*i);
        float3 v=source.sample(optics,uv+d*float(i),level(0.f)).rgb;
        if(!axis)v*=smoothstep(.40,1.12,max(v.r,max(v.g,v.b)));
        c+=v*w;total+=w;
    }
    result.write(half4(half3(c/total),1),tid);
}
float3 rolloff(float3 c){
    float3 x=max(c-.49,0.f);
    return min(c,.49f)+.55*x/(x+.55);
}
float3 gammaEncode(float3 v){
    return select(1.099*pow(max(v,0.f),float3(.45))-.099,v*4.5,v<.018);
}
kernel void finish(texture2d<float,access::read> photo [[texture(0)]],texture2d<float> glow [[texture(1)]],
                   device uchar4* bytes [[buffer(0)]],constant Uniform& u [[buffer(1)]],
                   uint2 p [[thread_position_in_grid]]){
    float2 uv=(float2(p)+.5)/u.output.xy;
    float3 c=photo.read(p).rgb;
    float3 b=glow.sample(optics,uv,level(0.f)).rgb;
    c+=b*u.grade.x*float3(1,.83,.72);
    float lum=luma(c);
    float2 center=uv*2-1;
    c*=u.grade.w*(1-u.grade.z*.5*dot(center,center));
    c=gammaEncode(rolloff(max(c,0.f)));
    float2 seed=float2(p)+u.timing.y*float2(19.713,8.472);
    float n=hash(seed)+hash(seed+float2(4.121,8.719))-1;
    c+=u.grade.y*n*(1.17+1.45*sqrt(saturate(lum)));
    bytes[p.y*uint(u.output.x)+p.x]=uchar4(uchar3(saturate(c)*255+.5),uchar(saturate(float(photo.read(p).a))*255+.5));
}
