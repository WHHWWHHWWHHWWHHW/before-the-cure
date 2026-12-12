shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_disabled;
uniform sampler2D leaf_map : source_color, repeat_disable, filter_linear_mipmap;
uniform float wind = 0.055;
varying float crown_light;
void vertex(){
 vec3 wp=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 float top=smoothstep(2.,15.,VERTEX.y);
 VERTEX.x+=wind*top*sin(TIME*.85+wp.x*.035+wp.z*.047);
 VERTEX.z+=wind*.6*top*sin(TIME*.61+wp.x*.067+wp.z*.028);
 vec3 outward=normalize(vec3(VERTEX.x*.20,.82,VERTEX.z*.20));
 NORMAL=normalize(mix(NORMAL,outward,.86));
 crown_light=.78+top*.22;
}
void fragment(){
 vec4 tex=texture(leaf_map,UV);
 if(tex.a<.23){discard;}
 ALBEDO=tex.rgb*COLOR.rgb*crown_light*vec3(.86,.94,.91);
 ROUGHNESS=.94;SPECULAR=.06;BACKLIGHT=vec3(.032,.039,.023);
}
