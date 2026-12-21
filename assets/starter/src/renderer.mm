#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
#include "film.hpp"
#include <map>
#include <chrono>
#include <dispatch/dispatch.h>

namespace {
using Texture=id<MTLTexture>;
using Pipeline=id<MTLComputePipelineState>;
using Buffer=id<MTLBuffer>;
struct Object {
    Buffer vbo,ibo;
    Texture tex,relief,reflection;
    uint32_t count;
    V4 params[3];
};
void check(bool ok,NSError* error=nil){
    if(!ok)throw std::runtime_error(error?error.localizedDescription.UTF8String:"Metal resource allocation failed");
}

struct GPU {
    id<MTLDevice> dev;
    id<MTLCommandQueue> queue;
    id<MTLLibrary> lib;
    id<MTLRenderPipelineState> raster;
    id<MTLDepthStencilState> solid,translucent;
    Pipeline integrate,glare,finish,prep;
    Texture color,depth,sum,light,blur,coverage;
    Buffer data,points;
    vector<Object> objects;
    std::map<string,Texture> textures,reliefs;
    int w,h;
    bool high,dynamicWorld;
    const MTLPixelFormat hdr=MTLPixelFormatRGBA16Float;
    Pipeline kernel(NSString* name){
        NSError* error=nil;
        auto f=[lib newFunctionWithName:name];
        check(f!=nil);
        auto p=[dev newComputePipelineStateWithFunction:f error:&error];
        check(p!=nil,error);return p;
    }
    Texture target(int width,int height,MTLPixelFormat format,MTLTextureUsage usage){
        auto desc=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:format width:width height:height mipmapped:NO];
        desc.usage=usage;desc.storageMode=MTLStorageModePrivate;
        auto t=[dev newTextureWithDescriptor:desc];check(t!=nil);return t;
    }
    Texture upload(string path){
        if(textures.count(path))return textures[path];
        @autoreleasepool {
            Image img("assets/"+path);
            size_t clear=0,opaque=0;
            for(auto& px:img.p){ clear+=px.a==0; opaque+=px.a==255; }
            fprintf(stderr,"%s %dx%d  transparent=%zu opaque=%zu total=%zu\n",
                    path.c_str(),img.w,img.h,clear,opaque,img.p.size());
            if(clear==img.p.size()) throw std::runtime_error("Empty texture "+path);
            auto desc=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:hdr width:img.w height:img.h mipmapped:YES];
            desc.usage=MTLTextureUsageShaderRead;desc.storageMode=MTLStorageModeShared;
            auto tex=[dev newTextureWithDescriptor:desc];check(tex!=nil);
            using Half4 = _Float16 __attribute__((ext_vector_type(4)));
            vector<Half4> raw(img.p.size());
            auto src=img.p.data();auto dst=raw.data();
            static _Float16 lut[256][256];
            static bool init=false;
            if(!init){
                for(int a=1;a<=255;a++)for(int i=0;i<=255;i++){
                    float x=sat(float(i)/a);
                    lut[a][i]=_Float16((a/255.f)*(x<.04045f?x/12.92f:powf((x+.055f)/1.055f,2.4f)));
                }
                init=true;
            }
            int width=img.w;
            dispatch_apply(img.h,dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),^(size_t row){
                for(size_t i=row*width;i<(row+1)*width;i++){
                    Pixel c=src[i];auto* T=lut[c.a];
                    dst[i]=Half4{T[c.r],T[c.g],T[c.b],_Float16(c.a/255.f)};
                }
            });
            [tex replaceRegion:MTLRegionMake2D(0,0,img.w,img.h) mipmapLevel:0 withBytes:dst bytesPerRow:img.w*8];
            auto cmd=[queue commandBuffer];auto enc=[cmd blitCommandEncoder];
            [enc generateMipmapsForTexture:tex];[enc endEncoding];[cmd commit];
            textures[path]=tex;return tex;
        }
    }
    Texture detail(const string& path,Texture plate){
        if(reliefs.count(path))return reliefs[path];
        auto d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm
                width:plate.width height:plate.height mipmapped:YES];
        d.usage=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
        d.storageMode=MTLStorageModePrivate;
        auto m=[dev newTextureWithDescriptor:d];check(m!=nil);
        auto cmd=[queue commandBuffer];auto b=[cmd computeCommandEncoder];
        [b setComputePipelineState:prep];[b setTexture:plate atIndex:0];[b setTexture:m atIndex:1];
        run(b,int(plate.width),int(plate.height));
        auto blit=[cmd blitCommandEncoder];[blit generateMipmapsForTexture:m];[blit endEncoding];[cmd commit];
        reliefs[path]=m;return m;
    }
    GPU(const Config& c):w(c.width),h(c.height),high(c.highQuality),dynamicWorld(c.dynamicWorld){
        dev=MTLCreateSystemDefaultDevice();
        if(!dev) throw std::runtime_error("No Metal device available");
        queue=[dev newCommandQueue];
        NSError* err=nil;
        auto src=[NSString stringWithContentsOfFile:@"shaders/film.metal" encoding:NSUTF8StringEncoding error:&err];
        check(src!=nil,err);
        if(dynamicWorld){
            auto world=[NSString stringWithContentsOfFile:@"shaders/world.metal" encoding:NSUTF8StringEncoding error:&err];
            check(world!=nil,err);
            src=[world stringByAppendingString:src];
        }
        if(high){
            auto extra=[NSString stringWithContentsOfFile:@"shaders/relief.metal" encoding:NSUTF8StringEncoding error:&err];
            check(extra!=nil,err);
            src=[extra stringByAppendingString:src];
        }
        lib=[dev newLibraryWithSource:src options:nil error:&err];check(lib!=nil,err);
        auto desc=[MTLRenderPipelineDescriptor new];
        desc.vertexFunction=[lib newFunctionWithName:@"project"];
        desc.fragmentFunction=[lib newFunctionWithName:@"plate"];
        desc.depthAttachmentPixelFormat=MTLPixelFormatDepth32Float;
        auto blend=desc.colorAttachments[0];blend.pixelFormat=hdr;
        blend.blendingEnabled=YES;
        blend.sourceRGBBlendFactor=blend.sourceAlphaBlendFactor=MTLBlendFactorOne;
        blend.destinationRGBBlendFactor=blend.destinationAlphaBlendFactor=MTLBlendFactorOneMinusSourceAlpha;
        if(high){
            prep=kernel(@"makeRelief");
            auto mask=desc.colorAttachments[1];mask.pixelFormat=MTLPixelFormatR8Unorm;
            mask.blendingEnabled=YES;
            mask.sourceRGBBlendFactor=MTLBlendFactorOne;
            mask.destinationRGBBlendFactor=MTLBlendFactorOneMinusSourceAlpha;
            coverage=target(w*c.scale,h*c.scale,mask.pixelFormat,MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead);
            // The high shader always has a valid buffer binding, including daylight-only scenes.
            PointLight unused{};
            points=[dev newBufferWithBytes:c.points.empty()?&unused:c.points.data()
                    length:std::max(size_t(1),c.points.size())*sizeof(PointLight) options:MTLResourceStorageModeShared];
            check(points!=nil);
        }
        raster=[dev newRenderPipelineStateWithDescriptor:desc error:&err];check(raster!=nil,err);
        auto ds=[MTLDepthStencilDescriptor new];ds.depthCompareFunction=MTLCompareFunctionLessEqual;
        ds.depthWriteEnabled=YES;solid=[dev newDepthStencilStateWithDescriptor:ds];
        ds.depthWriteEnabled=NO;translucent=[dev newDepthStencilStateWithDescriptor:ds];
        integrate=kernel(@"integrate");
        glare=kernel(@"glare");finish=kernel(@"finish");
        color=target(w*c.scale,h*c.scale,hdr,MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead);
        depth=target(w*c.scale,h*c.scale,MTLPixelFormatDepth32Float,
                     high?MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead:MTLTextureUsageRenderTarget);
        auto rw=MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite;
        sum=target(w,h,hdr,rw);
        light=target(w/4,h/4,hdr,rw);blur=target(w/4,h/4,hdr,rw);
        data=[dev newBufferWithLength:w*h*4 options:MTLResourceStorageModeShared];
        for(auto& d:geometry(c)){
            Object obj;
            obj.vbo=[dev newBufferWithBytes:d.vertices.data() length:d.vertices.size()*sizeof(Vertex) options:MTLResourceStorageModeShared];
            obj.ibo=[dev newBufferWithBytes:d.indices.data() length:d.indices.size()*4 options:MTLResourceStorageModeShared];
            obj.count=(uint32_t)d.indices.size();obj.params[0]=d.tint;obj.params[1]=d.material;
            obj.tex=upload(d.texture);
            obj.params[2]=d.effect;
            if(dynamicWorld) obj.reflection=d.reflection.empty()?obj.tex:upload(d.reflection);
            if(high) obj.relief=d.material.w>0 ? detail(d.texture,obj.tex) : obj.tex;
            objects.push_back(obj);
        }
        if(high) fprintf(stderr,"Metal+ | %zu relief textures | %zu point lights | GGX + depth contact\n",reliefs.size(),c.points.size());
        fprintf(stderr,"%s | %zu textures | %dx%d internal | up to %d shutter samples\n",dev.name.UTF8String,textures.size(),w*c.scale,h*c.scale,c.samples);
    }
    void pass(id<MTLCommandBuffer> cmd,Uniform u){
        auto r=[MTLRenderPassDescriptor renderPassDescriptor];
        auto ca=r.colorAttachments[0];ca.texture=color;ca.loadAction=MTLLoadActionClear;
        ca.clearColor=MTLClearColorMake(0,0,0,0);ca.storeAction=MTLStoreActionStore;
        auto z=r.depthAttachment;z.texture=depth;z.loadAction=MTLLoadActionClear;
        z.clearDepth=1;z.storeAction=high?MTLStoreActionStore:MTLStoreActionDontCare;
        if(high){
            auto mask=r.colorAttachments[1];mask.texture=coverage;mask.loadAction=MTLLoadActionClear;
            mask.clearColor=MTLClearColorMake(0,0,0,0);mask.storeAction=MTLStoreActionStore;
        }
        auto e=[cmd renderCommandEncoderWithDescriptor:r];
        [e setRenderPipelineState:raster];
        [e setVertexBytes:&u length:sizeof(u) atIndex:1];[e setFragmentBytes:&u length:sizeof(u) atIndex:1];
        if(high) [e setFragmentBuffer:points offset:0 atIndex:3];
        for(auto& obj:objects){
            [e setDepthStencilState:obj.params[1].x>0?translucent:solid];
            [e setVertexBuffer:obj.vbo offset:0 atIndex:0];
            [e setVertexBytes:obj.params length:sizeof(obj.params) atIndex:2];
            [e setFragmentBytes:obj.params length:sizeof(obj.params) atIndex:2];
            [e setFragmentTexture:obj.tex atIndex:0];
            if(high) [e setFragmentTexture:obj.relief atIndex:1];
            if(dynamicWorld) [e setFragmentTexture:obj.reflection atIndex:2];
            [e drawIndexedPrimitives:MTLPrimitiveTypeTriangle indexCount:obj.count indexType:MTLIndexTypeUInt32 indexBuffer:obj.ibo indexBufferOffset:0];
        }
        [e endEncoding];
        auto b=[cmd computeCommandEncoder];
        [b setComputePipelineState:integrate];[b setTexture:color atIndex:0];[b setTexture:sum atIndex:1];
        if(high){[b setTexture:depth atIndex:2];[b setTexture:coverage atIndex:3];}
        [b setBytes:&u length:sizeof(u) atIndex:0];
        run(b,w,h);
    }
    void run(id<MTLComputeCommandEncoder> b,int x,int y){
        [b dispatchThreads:MTLSizeMake(x,y,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];[b endEncoding];
    }
    double draw(const Config& c,int no){
        float t=float(no)/(c.frames-1);
        auto cmd=[queue commandBuffer];
        int samples=c.frameSamples.empty()?c.samples:c.frameSamples[no];
        for(int i=0;i<samples;i++){
            float dt=((i+.5f)/samples-.5f)*c.shutter/(360.f*(c.frames-1));
            pass(cmd,uniform(c,t+dt,no,i,samples));
        }
        auto u=uniform(c,t,no,0,samples);
        id<MTLComputeCommandEncoder> b;
        for(unsigned i=0;i<2;i++){
            b=[cmd computeCommandEncoder];[b setComputePipelineState:glare];
            [b setTexture:i?light:sum atIndex:0];[b setTexture:i?blur:light atIndex:1];
            [b setBytes:&i length:sizeof(i) atIndex:0];run(b,w/4,h/4);
        }
        b=[cmd computeCommandEncoder];[b setComputePipelineState:finish];
        [b setTexture:sum atIndex:0];[b setTexture:blur atIndex:1];
        [b setBuffer:data offset:0 atIndex:0];[b setBytes:&u length:sizeof(u) atIndex:1];run(b,w,h);
        [cmd commit];[cmd waitUntilCompleted];check(cmd.status==MTLCommandBufferStatusCompleted,cmd.error);
        return c.probeFrames.empty()?0.0:std::max(0.0,cmd.GPUEndTime-cmd.GPUStartTime);
    }
};
}
void render(const Config& c){
    @autoreleasepool {
        using clock=std::chrono::steady_clock;
        auto start=clock::now();
        GPU gpu(c);
        if(!c.probeFrames.empty()){
            auto seconds=[](clock::time_point since){
                return std::chrono::duration<double>(clock::now()-since).count();
            };
            double setup=seconds(start);
            gpu.draw(c,c.probeFrames.front()); // Exclude first-use initialization from frame timings.
            double warm=seconds(start)-setup;
            NSMutableArray* frames=[NSMutableArray array];
            for(int n:c.probeFrames) @autoreleasepool {
                auto begin=clock::now();
                double device=gpu.draw(c,n);
                [frames addObject:@{@"frame":@(n),@"gpu_s":@(device),@"wall_s":@(seconds(begin))}];
            }
            NSDictionary* summary=@{@"device":gpu.dev.name,@"physical_bytes":@([NSProcessInfo processInfo].physicalMemory),
                @"working_set_bytes":@(gpu.dev.recommendedMaxWorkingSetSize),
                @"allocated_bytes":@(gpu.dev.currentAllocatedSize),@"textures":@(gpu.textures.size()),
                @"setup_s":@(setup),@"warmup_s":@(warm),@"samples":frames};
            NSData* json=[NSJSONSerialization dataWithJSONObject:summary options:0 error:nil];
            if(!json || fwrite(json.bytes,1,json.length,stdout)!=json.length)
                throw std::runtime_error("Cannot write Metal profile");
            return;
        }
        for(int n=0;n<c.frames;n++) @autoreleasepool {
            gpu.draw(c,n);
            size_t pixels=size_t(c.width)*c.height;
            auto* out=static_cast<const Pixel*>(gpu.data.contents);
            // Alpha is coverage, not encoded in the deliverable.
            for(size_t i=0;i<pixels;i++) if(out[i].a<254)
                throw std::runtime_error("Uncovered background at frame "+std::to_string(n)+
                    " x="+std::to_string(i%c.width)+" y="+std::to_string(i/c.width));
            if(fwrite(out,sizeof(Pixel),pixels,stdout)!=pixels) throw std::runtime_error("Encoder closed");
            if(n==0||n==c.frames-1||(n+1)%30==0){
                double seconds=std::chrono::duration<double>(clock::now()-start).count();
                fprintf(stderr,"frame %d / %d   %.2f s\n",n+1,c.frames,seconds);
            }
        }
    }
}
