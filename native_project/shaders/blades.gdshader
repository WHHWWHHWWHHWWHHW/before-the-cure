shader_type spatial;
render_mode cull_disabled,diffuse_burley,specular_disabled;
varying vec3 hue;
void vertex(){
 vec3 p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 float h=COLOR.r;
 float wave=sin(p.x*.54+p.z*.42+TIME*1.79)+.43*sin(p.z*2.2+TIME*3.74);
 float tint=sin(.23*p.x-.25*p.z)+.59*sin(p.z*.912-p.x*.426);
 VERTEX.xz+=vec2(.028,.018)*wave*h*h;
 float d=distance(p,CAMERA_POSITION_WORLD);
 VERTEX.y*=smoothstep(.5,1.76,d);
 VERTEX.y-=.83*(1.-smoothstep(.50,1.34,d));
 VERTEX.y*=1.-.86*smoothstep(31.,49.,d);
 hue=mix(vec3(.044,.082,.019),vec3(.193,.181,.064),clamp(.4+tint*.22+COLOR.g*.35,0.,1.))*(.27+.97*h);
}
void fragment(){if(length(VERTEX)<.72){discard;} ALBEDO=hue;ROUGHNESS=.95;BACKLIGHT=hue*.31;}
