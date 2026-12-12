shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_disabled;
uniform sampler2D leaf_map : source_color,repeat_disable,filter_linear_mipmap;
varying float shade;
void vertex(){
 vec3 p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 float h=clamp(COLOR.r,0.,1.);
 VERTEX.xz+=vec2(.024,.014)*h*h*(sin(p.x*.45+p.z*.32+TIME*2.)+.38*sin(TIME*4.7+p.z*3.));
 NORMAL=normalize(mix(NORMAL,vec3(0,1,0),.69));
 shade=(.53+.45*h)*(.95+.1*sin(p.x*.33-p.z*.42));
}
void fragment(){
 vec4 tex=texture(leaf_map,UV);
 if(tex.a<.37 || length(VERTEX)<.84){discard;}
 ALBEDO=tex.rgb*shade*vec3(.86,.84,.78);
 ROUGHNESS=.93;
 BACKLIGHT=tex.rgb*.16;
}
