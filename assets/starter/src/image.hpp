#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <vector>
using std::string;
using std::vector;
inline float sat(float x) { return std::clamp(x,0.f,1.f); }
// All CPU pixels use premultiplied sRGB. Conversion to linear takes place at upload.
struct Pixel {
    uint8_t r,g,b,a;
};
struct Image {
    int w,h;
    vector<Pixel> p;
    explicit Image(const string& name);
    Pixel get(int x,int y)const{return p[std::clamp(x,0,w-1)+std::clamp(y,0,h-1)*w];}
};
