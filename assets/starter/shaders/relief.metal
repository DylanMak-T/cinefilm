// Prepended to film.metal only for the high-quality Metal pipeline.
#define CINEFILM_HIGH 1
#include <metal_stdlib>
using namespace metal;

struct PointLight {float4 positionPower, colorRadius;};

// Bounded surface detail, anchored to the source texture. Ignore alpha cutouts
// and protect highlights already exposed in the photographed material.
float relHeight(texture2d<float,access::read> im,int2 p,float fallback){
    int2 last=int2(im.get_width(),im.get_height())-1;
    float4 v=im.read(uint2(clamp(p,int2(0),last)));
    float l=dot(v.rgb,float3(.2126,.7152,.0722))/max(v.a,.001f);
    return mix(fallback,sqrt(max(l,0.f)),smoothstep(.84f,1.f,v.a));
}
kernel void makeRelief(texture2d<float,access::read> im [[texture(0)]],
                       texture2d<half,access::write> bump [[texture(1)]],uint2 p [[thread_position_in_grid]]){
    float4 tex=im.read(p);
    float h=relHeight(im,int2(p),.4f);
    float2 g=0;
    float concavity=0;
    for(int k=1;k<=4;k*=2){
        float a=relHeight(im,int2(p)+int2(k,0),h), b=relHeight(im,int2(p)-int2(k,0),h);
        float c=relHeight(im,int2(p)+int2(0,k),h), d=relHeight(im,int2(p)-int2(0,k),h);
        g+=float2(b-a,d-c)*(.76f/k);
        concavity+=max(0.f,.25f*(a+b+c+d)-h);
    }
    float keep=smoothstep(.82f,1.f,tex.a)*(1.f-smoothstep(.78f,1.f,h));
    g=g*keep/(1.f+4.f*length(g));
    bump.write(half4(.5f+g.x,.5f+g.y,1.f-min(.42f,concavity*.8f)*keep,keep),p);
}

float3 unitVector(float3 x){
    return x*rsqrt(max(dot(x,x),1e-20f));
}
float3 microfacet(float3 n,float3 V,float3 L,float roughness,float3 diffuse){
    const float PI=3.14159265f;
    float3 H=unitVector(V+L);
    float nv=max(.09f,dot(n,V)),nl=saturate(dot(n,L)),nh=saturate(dot(n,H));
    float a2=powr(roughness,4.f),k=(roughness+1)*(roughness+1)*.125f;
    float w=nh*nh*(a2-1.f)+1.f;
    float D=a2/(PI*w*w);
    float F=.037f+.963f*powr(1.f-saturate(dot(H,V)),5.f);
    float vis=.25f/((nv*(1.f-k)+k)*(nl*(1.f-k)+k));
    return nl*((1.f-F)*diffuse/PI+min(.08f,D*F*vis));
}

float3 relight(float3 c,float3 pos,float2 uv,float4 eye,float3 key,float4 info,
               float rough,device const PointLight* lights){
    float3 V=unitVector(eye.xyz-pos);
    // Derive the texture basis from the projected mesh so roll does not rotate the relief.
    float3 dx=dfdx(pos),dy=dfdy(pos);
    float2 du=dfdx(uv),dv=dfdy(uv);
    float s=du.x*dv.y<du.y*dv.x?-1.f:1.f;
    float3 T=unitVector(dx*dv.y-dy*du.y)*s;
    float3 B=unitVector(dy*du.x-dx*dv.x)*s;
    float3 N=unitVector(cross(B,T));
    if(dot(N,V)<0)N=-N;
    N=unitVector(N+(info.x-.5f)*T+(info.y-.5f)*B);
    float3 sky=1.34f*microfacet(N,V,key,rough,c);
    float3 base=mix(c,.823f*c+sky,.68f)*mix(1.f,info.z,.78f);
    float3 bounce=0;
    for(uint i=0;i<uint(eye.w);i++){
        PointLight lamp=lights[i];
        float3 r=lamp.positionPower.xyz-pos;
        float r2=dot(r,r),limit=lamp.colorRadius.w*lamp.colorRadius.w;
        if(r2>=limit)continue;
        float fade=1.f-smoothstep(.16f*limit,limit,r2);
        float attenuation=lamp.positionPower.w*fade/(1.15f+r2);
        bounce+=attenuation*lamp.colorRadius.rgb*microfacet(N,V,unitVector(r),rough,c);
    }
    return mix(c,base+min(bounce,float3(.65f)),info.w);
}

// Evaluate opposite tap pairs at each shutter sample, before temporal integration.
// q - deviceDepth = near * q / viewDepth. Ratios cancel the near plane.
float contact(depth2d<float,access::read> depth,texture2d<float,access::read> mask,float2 xy,float q){
    int2 size=int2(depth.get_width(),depth.get_height());
    int2 at=int2(xy*float2(size));
    float weight=mask.read(uint2(at)).r;
    if(weight<=0.f)return 1.f;
    float inv=q-depth.read(uint2(at));
    float total=0;
    const float2 dirs[]={float2(1,0),float2(.707f,.707f),float2(0,1),float2(-.707f,.707f)};
    for(int ring=0;ring<3;ring++){
        float radius=(ring==0?2.5f:(ring==1?7.5f:15.f))*float(max(size.x,size.y))/1920.f;
        for(int j=0;j<4;j++){
            int2 off=int2(round(dirs[j]*max(1.f,radius)));
            uint2 a=uint2(clamp(at+off,int2(0),size-1)),b=uint2(clamp(at-off,int2(0),size-1));
            float2 neighbor=q-float2(depth.read(a),depth.read(b));
            float2 dz=1.f-inv/max(neighbor,float2(1e-8f));
            float2 close=smoothstep(.0015f,.016f,dz)*(1.f-smoothstep(.032f,.21f,dz));
            float balanced=smoothstep(.0008f,.012f,dz.x+dz.y);
            total+=dot(close,float2(mask.read(a).r,mask.read(b).r))*balanced*(ring==0?1.45f:(ring==1?.95f:.60f));
        }
    }
    return max(.72f,1.f-weight*.89f*total/24.f);
}
