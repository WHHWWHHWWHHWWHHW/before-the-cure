shader_type spatial;
render_mode cull_disabled;
uniform sampler2D road_color:source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D road_normal:repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D arm:repeat_enable,filter_linear_mipmap;
uniform float wet=0.;
uniform float strength=1.;
varying vec3 pos;
void vertex(){pos=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
float rnd(vec2 p){return fract(sin(dot(p,vec2(13.139,75.773)))*43286.977);}
float noise(vec2 p){vec2 r=fract(p),u=r*r*(3.-2.*r),a=floor(p);return mix(mix(rnd(a),rnd(a+vec2(1.,0)),u.x),mix(rnd(a+vec2(0,1.)),rnd(a+vec2(1)),u.x),u.y);}
void fragment(){
 vec3 tex=texture(road_color,UV).rgb;
 float a=dot(tex,vec3(.25,.65,.10));
 float m=noise(pos.xz*.12)*.52+noise(pos.xz*.48)*.31+noise(pos.xz*2.7)*.17;
 float puddles=wet*smoothstep(.39,.67,m);
 float lane=abs(fract(UV.x*1.09)-.5);
 vec3 gray=vec3(.91,.981,1.04)*a;
 ALBEDO=mix(tex,gray,.86)*COLOR.rgb*strength*(.72+.44*m+.16*smoothstep(.1,.28,lane))*(1.-.33*wet-.1*puddles);
 vec3 maps=texture(arm,UV).rgb;
 AO=maps.r;NORMAL_MAP=texture(road_normal,UV).rgb;
 NORMAL_MAP_DEPTH=.84-.74*puddles;
 ROUGHNESS=mix(maps.g*.98,.09,puddles+.19*wet*(1.-puddles));SPECULAR=.36+.23*wet;
}
