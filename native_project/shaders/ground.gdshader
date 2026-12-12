shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
uniform sampler2D grass_tex : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D duff_tex : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D stone_tex : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D grass_n : repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D duff_n : repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D stone_n : repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D habitat : repeat_disable,filter_linear;
uniform sampler2D leafy : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D leafy_n : repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D trail : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform vec2 extent=vec2(11711.2,8894.8);
uniform float wet=0.0;
varying vec3 world_p;
varying vec3 nworld;
float hash(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*4375.5857);}
float value_noise(vec2 p){vec2 u=fract(p);u=u*u*(3.-2.*u);vec2 q=floor(p);return mix(mix(hash(q),hash(q+vec2(1,0)),u.x),mix(hash(q+vec2(0,1)),hash(q+vec2(1)),u.x),u.y);}
void vertex(){world_p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;nworld=normalize(MODEL_NORMAL_MATRIX*NORMAL);TANGENT=normalize(vec3(1.,0.,0.)-NORMAL*NORMAL.x);BINORMAL=normalize(cross(TANGENT,NORMAL));}
void fragment(){
 vec2 xz=world_p.xz;vec2 reg=xz/extent;vec3 mask=texture(habitat,reg).rgb;float detail=1.-smoothstep(65.,300.,distance(CAMERA_POSITION_WORLD,world_p));
 float inmap=step(0.,reg.x)*step(reg.x,1.)*step(0.,reg.y)*step(reg.y,1.);
 float macro=value_noise(xz*.0071)*.53+value_noise(xz*.022)*.27+value_noise(xz*.0008)*.20;
 float slope=1.-max(.0,nworld.y);float wild=mix(.64+value_noise(xz*.0017)*.31,mask.r,inmap);float rip=mask.g*inmap;
 float forest=smoothstep(.31,.81,wild+macro*.24-.1);float rock=clamp(smoothstep(.22,.63,slope)+smoothstep(1010.,1510.,world_p.y)*.66+rip*(1.-wild)*.72,0.,1.);
 vec2 uv=xz*.37,uq=vec2(xz.y,-xz.x)*.285+vec2(4.72,1.17);float patch=smoothstep(.24,.77,value_noise(xz*.086));
 vec3 grass=mix(texture(grass_tex,uv).rgb,texture(grass_tex,uq).rgb,patch)*vec3(.486,.748,.596);
 vec3 duff=mix(texture(duff_tex,xz*.41).rgb,texture(duff_tex,uq*.89).rgb,patch);
 float weeds=smoothstep(.22,.69,value_noise(xz*.176)*.76+.27*macro);
 grass=mix(grass,texture(leafy,xz*.49).rgb*vec3(.61,.84,.72),weeds*.83);
 duff=mix(duff,texture(trail,uq*1.53).rgb*.82,.52*patch);
 vec3 stone=texture(stone_tex,xz*.22+world_p.y*.064).rgb;
 float fleck=value_noise(xz*.032)*.38+value_noise(xz*.009)*.36+value_noise(xz*.0015)*.26;
 vec3 fargrass=mix(vec3(.062,.086,.045),vec3(.147,.169,.086),fleck);
 vec3 farduff=mix(vec3(.025,.052,.043),vec3(.079,.115,.076),fleck);
 vec3 ground=mix(mix(fargrass,grass,detail*.94),mix(farduff,duff,detail*.84),forest);
 vec3 farstone=mix(vec3(.135,.145,.14),vec3(.31,.30,.268),fleck);
 ground=mix(ground,mix(farstone,stone,.23+detail*.72),rock);
 float snow=smoothstep(1570.,1900.,world_p.y+macro*230.)*smoothstep(.24,.85,nworld.y);
 ground=mix(ground,vec3(.78,.82,.82),snow);
 ALBEDO=ground*mix(.76,1.15,macro)*(1.-.23*wet);
 NORMAL_MAP=mix(mix(mix(texture(grass_n,uv).rgb,texture(leafy_n,xz*.49).rgb,weeds),texture(duff_n,xz*.41).rgb,forest),texture(stone_n,xz*.22).rgb,rock);
 NORMAL_MAP_DEPTH=detail*.86;ROUGHNESS=.97-.28*wet;SPECULAR=.22;
}
