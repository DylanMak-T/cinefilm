#import <Foundation/Foundation.h>
#include "film.hpp"

// film.py checks shape, ranges and paths before handing the shot to Metal.
static NSDictionary* readJSON(NSString* path) {
    NSData* data = [NSData dataWithContentsOfFile:path];
    id json = data ? [NSJSONSerialization JSONObjectWithData:data options:0 error:nil] : nil;
    if (![json isKindOfClass:NSDictionary.class]) throw std::runtime_error("Unreadable configuration");
    return json;
}
static V3 xyz(NSArray* v) {return {[v[0] floatValue],[v[1] floatValue],[v[2] floatValue]};}
static V4 xyzw(NSArray* v) {return simd_make_float4(xyz(v),[v[3] floatValue]);}

static Config settings(bool preview, NSString* quality) {
    NSDictionary *s=readJSON(@"config/scene.json"), *a=readJSON(@"config/camera.json");
    Config c{};
    quality=quality ?: s[@"quality"] ?: @"standard";
    c.highQuality=[quality isEqual:@"high"];
    if(!c.highQuality && ![quality isEqual:@"standard"]) throw std::runtime_error("Unknown rendering quality");
    if(c.highQuality){
        NSDictionary* lighting=s[@"lighting"];
        c.keyDirection=simd_normalize(lighting[@"key_direction"] ? xyz(lighting[@"key_direction"]) : V3{-.58f,-.71f,-.42f});
        for(NSDictionary* light in lighting[@"points"]){
            V3 color=light[@"color"] ? xyz(light[@"color"]) : V3{1,1,1};
            c.points.push_back({simd_make_float4(xyz(light[@"position"]),[light[@"power"] floatValue]),
                                simd_make_float4(color,[light[@"radius"] floatValue])});
        }
    }
    c.width=[s[@"width"] intValue]; c.height=[s[@"height"] intValue];
    c.frames=[s[@"frames"] intValue]; c.fps=[s[@"fps"] intValue];
    NSDictionary* env=s[@"environment"];
    c.dynamicWorld=env!=nil;
    if(c.dynamicWorld){
        NSArray* wind=env[@"wind"] ?: @[@2,@0];
        c.env.wind={[wind[0] floatValue],[wind[1] floatValue],0,[env[@"phase"] floatValue]};
        c.env.water={[env[@"water_y"] floatValue],[(env[@"amplitude_m"] ?: @0.08) floatValue],
                     [(env[@"wavelength_m"] ?: @5) floatValue],[env[@"wake_m"] floatValue]};
        V3 sky=env[@"sky"] ? xyz(env[@"sky"]) : V3{.46f,.58f,.72f};
        c.env.sky=simd_make_float4(sky,[env[@"haze_per_m"] floatValue]);
        if(env[@"vessel"]) c.env.vessel=xyzw(env[@"vessel"]);
        if([[NSFileManager defaultManager] fileExistsAtPath:@"config/direction.json"]){
            NSDictionary* direction=readJSON(@"config/direction.json");
            c.startFrame=[direction[@"shot"][@"start_frame"] intValue];
        }
    }
    c.scale=[s[@"supersampling"] intValue]; c.samples=[s[@"time_samples"] intValue];
    if (preview) {
        c.width=c.width/4*2; c.height=c.height/4*2;
        c.scale=1; c.samples=std::min(2,c.samples);
    }
    if([s[@"sample_ranges"] count]){
        c.frameSamples.assign(c.frames,c.samples);
        for(NSArray* span in s[@"sample_ranges"]){
            int begin=[span[0] intValue],end=[span[1] intValue],count=[span[2] intValue];
            if(begin<0 || end>c.frames || begin>=end || count<1)
                throw std::runtime_error("Invalid shutter sampling range");
            if(preview)count=std::min(2,count);
            std::fill(c.frameSamples.begin()+begin,c.frameSamples.begin()+end,count);
            c.samples=std::max(c.samples,count);
        }
    }
    c.grade={[s[@"bloom"] floatValue],[s[@"grain"] floatValue],
             [s[@"vignette"] floatValue],[s[@"exposure"] floatValue]};
    c.focal=[a[@"focal_mm"] floatValue]*std::max(c.width,c.height)/36.f;
    c.focus=[a[@"focus_m"] floatValue]; c.defocus=[a[@"defocus"] floatValue];
    c.shutter=[a[@"shutter_degrees"] floatValue]; c.ease=[a[@"ease"] floatValue];
    for(NSDictionary *key in a[@"keys"])
        c.keys.push_back({[key[@"t"] floatValue],xyz(key[@"position"]),xyz(key[@"rotation"])});
    for(NSDictionary *key in a[@"vehicle_keys"])
        c.vehicleKeys.push_back({[key[@"t"] floatValue],xyz(key[@"position"]),xyz(key[@"rotation"])});
    for(NSDictionary *d in s[@"layers"]) {
        Layer l{};
        l.id=[d[@"id"] UTF8String]; l.file=[d[@"file"] UTF8String];
        l.screen=[d[@"space"] isEqual:@"screen"];
        l.vehicle=[d[@"space"] isEqual:@"vehicle"];
        if(c.highQuality && !l.screen && !l.vehicle && ![d[@"unlit"] boolValue])
            l.roughness=[(d[@"roughness"] ?: @0.64) floatValue];
        l.z=[d[@"z"] floatValue];
        if(d[@"mesh"]){
            l.mesh=[d[@"mesh"] UTF8String];
            l.trackWorld=xyz(d[@"track_xyz"]);
        }
        NSString* effect=d[@"effect"];
        if([effect isEqual:@"water"]){
            l.effect.x=1;
            l.surface=xyzw(d[@"surface"]);
            float cells=std::max(l.surface.z,l.surface.w)*18.f/c.env.water.z;
            l.grid=d[@"grid"] ? [d[@"grid"] intValue] :
                int(std::clamp(ceilf(cells),24.f,preview?192.f:512.f));
            l.roughness=0;
            if(d[@"reflection"]){
                l.reflection=[d[@"reflection"] UTF8String];
                l.effect.z=1;
            }
        }else if([effect isEqual:@"float"]) l.effect.x=2;
        else if([effect isEqual:@"sway"]) l.effect.x=3;
        else if([effect isEqual:@"drift"]) l.effect.x=4;
        l.effect.y=[(d[@"response"] ?: @1) floatValue];
        l.at=[(d[@"at"] ?: a[@"anchor"]) floatValue];
        l.opacity=[(d[@"opacity"] ?: @1) floatValue];
        l.endOpacity=d[@"end_opacity"] ? [d[@"end_opacity"] floatValue] : l.opacity;
        l.tint=d[@"tint"] ? xyz(d[@"tint"]) : V3{1,1,1};
        l.inverse=d[@"inverse_slope"]!=nil;
        NSArray *r=d[@"rect"], *slope=d[@"inverse_slope"] ?: d[@"slope"];
        NSArray *track=d[@"track_uv"], *fade=d[@"fade"];
        l.hasTrack=track!=nil;
        l.track=track ? V2{[track[0] floatValue],[track[1] floatValue]} : V2{.5f,.5f};
        l.fade=fade ? V2{[fade[0] floatValue],[fade[1] floatValue]} : V2{0,1};
        if(r)l.rect=xyzw(r);
        if (slope) l.slope={[slope[0] floatValue],[slope[1] floatValue]};
        if (d[@"map"]) {l.map=[d[@"map"] UTF8String]; l.relief=[d[@"relief"] floatValue];}
        c.layers.push_back(l);
    }
    // The exterior and the moving interior have independent coordinate systems.
    std::stable_sort(c.layers.begin(),c.layers.end(),[](const Layer& a,const Layer& b) {
        if(a.screen!=b.screen) return !a.screen;
        if(a.vehicle!=b.vehicle) return !a.vehicle;
        return !a.screen && a.z>b.z;
    });
    return c;
}

int main(int argc,char** argv) try {
    @autoreleasepool {
        if(argc!=3 && argc!=4) throw std::runtime_error("Use python3 film.py preview, profile or final");
        Config c=settings(string(argv[1])=="preview",argc==4 ? @(argv[3]) : nil);
        if(string(argv[1])=="profile"){
            for(NSString* item in [@(argv[2]) componentsSeparatedByString:@","]){
                int i=item.intValue;
                if(i<0 || i>=c.frames) throw std::runtime_error("Invalid profile frame");
                c.probeFrames.push_back(i);
            }
            render(c);
            return 0;
        }
        calibrate(c,argv[2]);
        render(c);
    }
    return 0;
} catch (const std::exception& e) {
    std::cerr << "Render failed: " << e.what() << '\n';
    return 1;
}
