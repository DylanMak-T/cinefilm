#pragma once
#include "film.hpp"
#include <fstream>
#include <map>
#include <sstream>

// One material per layer. Coordinates are already in film world space.
// Accept triangulated OBJ with explicit UVs, including independent UV seams.
inline void loadMesh(const Layer& layer,Draw& out){
    std::ifstream file("assets/"+layer.mesh);
    if(!file) throw std::runtime_error("Cannot open mesh "+layer.mesh);
    vector<V3> xyz;
    vector<V2> uv;
    std::map<std::pair<int,int>,uint32_t> seen;
    string line;
    size_t number=0;
    auto invalid=[&](){
        throw std::runtime_error("Expected triangulated OBJ with v/vt faces in "+layer.mesh+
                                 " at line "+std::to_string(number));
    };
    while(std::getline(file,line)){
        ++number;
        std::istringstream row(line);
        string tag;
        row>>tag;
        if(tag=="v"){
            float x,y,z;
            if(!(row>>x>>y>>z) || !std::isfinite(x+y+z)) invalid();
            xyz.push_back(V3{x,y,z});
        }else if(tag=="vt"){
            float u,v;
            if(!(row>>u>>v) || !std::isfinite(u+v)) invalid();
            uv.push_back(V2{u,1-v});
        }else if(tag=="f"){
            string token;
            int count=0;
            while(row>>token && token[0]!='#'){
                std::istringstream index(token);
                int i,j;
                char slash;
                if(++count>3 || !(index>>i>>slash>>j) || slash!='/' ||
                   (index.peek()!=EOF && index.peek()!='/')) invalid();
                if(i<0)i+=int(xyz.size())+1;
                if(j<0)j+=int(uv.size())+1;
                if(i<1 || j<1 || size_t(i)>xyz.size() || size_t(j)>uv.size())invalid();
                auto [it,added]=seen.emplace(std::make_pair(i,j),uint32_t(out.vertices.size()));
                if(added) out.vertices.push_back({simd_make_float4(xyz[i-1],1),
                    {uv[j-1].x,uv[j-1].y,layer.fade.x,layer.fade.y}});
                out.indices.push_back(it->second);
            }
            if(count!=3)invalid();
        }
    }
    if(out.indices.empty())invalid();
}
