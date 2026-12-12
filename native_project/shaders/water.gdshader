shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
varying vec3 wp;
void vertex(){wp=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;TANGENT=vec3(1,0,0);BINORMAL=vec3(0,0,1);}
void fragment(){
 vec2 p=wp.xz;float t=TIME*.76;
 float a=sin(p.x*2.6+p.y*1.22+t*1.83)+.48*sin(p.y*4.7-p.x*1.37-t*1.3);
 float b=cos(p.y*3.0+p.x*.81-t*1.09)+.26*sin(p.x*7.9+t*2.3);
 float f=pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),3.);
 ALBEDO=mix(vec3(.085,.194,.175),vec3(.30,.43,.44),f)*(.91+.10*sin(p.y*.13+t*.25));
 NORMAL_MAP=vec3(.5+a*.085,.5+b*.067,1.);ROUGHNESS=.16;METALLIC=.31;SPECULAR=.83;
}
