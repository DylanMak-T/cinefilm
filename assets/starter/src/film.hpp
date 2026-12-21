#pragma once
#include "image.hpp"
#include <simd/simd.h>
#include <iostream>

using V2=simd_float2;
using V3=simd_float3;
using V4=simd_float4;
using Mat=simd_float4x4;

struct Layer {
    string id, file, map, mesh, reflection;
    V4 rect;
    V3 tint;
    V2 slope, track, fade;
    float z, at, relief, opacity, endOpacity, roughness;
    bool screen, vehicle, inverse, hasTrack;
    V3 trackWorld;
    V4 surface, effect;
    int grid;
};
struct Key { float t; V3 pos, angle; };
struct PointLight { V4 positionPower, colorRadius; };
struct Environment {
    V4 wind, water, sky, vessel;
};
struct Config {
    int width,height,frames,fps,scale,samples;
    float focal,focus,defocus,shutter,ease;
    V4 grade;
    vector<Layer> layers;
    vector<Key> keys, vehicleKeys;
    bool highQuality;
    V3 keyDirection;
    vector<PointLight> points;
    bool dynamicWorld;
    int startFrame;
    Environment env;
    vector<int> probeFrames, frameSamples;
};
struct Vertex { V4 world, uv; };
struct Draw {
    string texture, reflection;
    vector<Vertex> vertices;
    vector<uint32_t> indices;
    V4 tint, material, effect;
};
struct Uniform { Mat vp; V4 timing,grade,output; Mat vehicleVP; V4 eye, key; Environment env; };
Uniform uniform(const Config&,float,int,int,int);
vector<Draw> geometry(const Config&);
void calibrate(const Config&,const string&);
void render(const Config&);
