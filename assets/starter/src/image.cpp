#include "image.hpp"
#include <CoreGraphics/CoreGraphics.h>
#include <ImageIO/ImageIO.h>

static CFURLRef url(const string& f){
    return CFURLCreateFromFileSystemRepresentation(nullptr,(const UInt8*)f.data(),f.size(),false);
}
static const CGBitmapInfo format=kCGImageAlphaPremultipliedLast|uint32_t(kCGBitmapByteOrder32Big);

Image::Image(const string& name) {
    auto path=url(name);
    auto source=CGImageSourceCreateWithURL(path,nullptr);
    CFRelease(path);
    if(!source)throw std::runtime_error("Cannot read "+name);
    auto input=CGImageSourceCreateImageAtIndex(source,0,nullptr);
    CFRelease(source);
    if(!input)throw std::runtime_error("Bad image "+name);
    w=CGImageGetWidth(input); h=CGImageGetHeight(input); p.resize(w*h);
    auto space=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    auto ctx=CGBitmapContextCreate(p.data(),w,h,8,w*4,space,format);
    if(!ctx) throw std::runtime_error("Cannot decode "+name);
    CGContextSetBlendMode(ctx,kCGBlendModeCopy);
    CGContextDrawImage(ctx,CGRectMake(0,0,w,h),input);
    CGContextRelease(ctx); CGColorSpaceRelease(space); CGImageRelease(input);
}
