// Loaded only for scenes with an environment. Metres, Y down, XZ horizontal.
#define CINEFILM_WORLD 1
#include <metal_stdlib>
using namespace metal;

struct Environment {float4 wind,water,sky,vessel;};

float wakeHeight(float2 p,constant Environment& e){
    float2 v=e.vessel.zw;
    float speed=length(v);
    if(speed<.001f || e.water.w<=0.f)return 0.f;
    float2 axis=v/speed;
    float2 delta=p-e.vessel.xy-v*e.wind.z;
    float behind=-dot(delta,axis);
    if(behind<=0.f)return 0.f;
    float crossDist=abs(dot(delta,float2(-axis.y,axis.x)));
    float lambda=e.water.z;
    float lateral=(crossDist-.35f*behind)/(.11f*lambda+.045f*behind);
    return e.water.w*smoothstep(0.f,.35f*lambda,behind)*exp(-behind/(4.f*lambda)-lateral*lateral)
           *cos(lateral*3.f);
}

// Return displacement and its two analytic spatial derivatives. Floaters and water
// share exactly the same phase. The hull never responds to its own wake.
float3 swellAt(float2 p,constant Environment& e){
    float2 wind=e.wind.xy;
    float2 dir=length(wind)>.001f?normalize(wind):float2(1,0);
    float2 side=float2(-dir.y,dir.x);
    float3 wave=0;
    constexpr float4 bands[]={float4(1,0,1,.6f),float4(.8f,.6f,1.68f,.26f),
                              float4(.96f,-.28f,2.73f,.14f)};
    for(int i=0;i<3;i++){
        float4 b=bands[i];
        float k=6.2831853f*b.z/e.water.z;
        float2 kdir=k*(b.x*dir+b.y*side);
        float phase=dot(kdir,p)-sqrt(9.81f*k)*e.wind.z+e.wind.w+2.39f*i;
        wave+=b.w*float3(sin(phase),cos(phase)*kdir);
    }
    return e.water.y*wave;
}

float3 moveWorld(float3 pos,float2 uv,float4 effect,constant Environment& e,thread float2& slope){
    if(effect.x==1.f){
        float3 wave=swellAt(pos.xz,e);
        slope=wave.yz;
        float wake=wakeHeight(pos.xz,e);
        if(e.water.w>0.f){
            float d=.008f*e.water.z;
            slope+=(float2(wakeHeight(pos.xz+float2(d,0),e),wakeHeight(pos.xz+float2(0,d),e))-wake)/d;
        }
        pos.y-=wave.x+wake;
    }else if(effect.x==2.f){
        float2 origin=e.vessel.xy+e.vessel.zw*e.wind.z;
        float3 wave=swellAt(origin,e);
        // Rotate rigidly about the waterline with the two local wave slopes.
        float3 up=normalize(float3(-wave.y,-1.f,-wave.z));
        float3 right=normalize(float3(1,-wave.y,0));
        float3 forward=cross(up,right);
        float3 r=pos-float3(e.vessel.x,e.water.x,e.vessel.y);
        pos=float3(origin.x,e.water.x-wave.x,origin.y)+right*r.x-up*r.y+forward*r.z;
    }else if(effect.x==3.f){
        float anchor=saturate(1.f-uv.y);
        float gust=sin(dot(pos.xz,float2(.46f,.23f))-e.wind.z*1.6f+e.wind.w);
        pos.xz+=e.wind.xy*(.018f*effect.y*anchor*anchor*(1.f+.55f*gust));
    }else if(effect.x==4.f){
        pos.xz+=e.wind.xy*(e.wind.z*effect.y);
    }
    return pos;
}

float3 waterLight(float3 base,float alpha,float3 pos,float3 eye,float2 slope,
                  constant Environment& e,texture2d<float> panorama,bool useMap){
    float3 n=normalize(float3(-slope.x,-1.f,-slope.y));
    float3 v=normalize(eye-pos);
    float3 r=reflect(-v,n);
    float3 sky=e.sky.rgb;
    if(useMap){
        constexpr sampler envSampler(coord::normalized,s_address::repeat,t_address::clamp_to_edge,
                                     filter::linear,mip_filter::linear);
        float2 uv=float2(.5f+atan2(r.x,r.z)/6.2831853f,.5f+asin(clamp(r.y,-1.f,1.f))/3.14159265f);
        sky=panorama.sample(envSampler,uv).rgb;
    }
    float fresnel=.02f+.98f*powr(1.f-saturate(dot(v,n)),5.f);
    return mix(base,sky*alpha,fresnel);
}
