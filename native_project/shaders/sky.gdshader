shader_type sky;
uniform sampler2D panorama: filter_linear_mipmap,repeat_enable;
uniform sampler2D storm: filter_linear_mipmap,repeat_enable;
uniform sampler2D dusk: filter_linear_mipmap,repeat_enable;
uniform float daylight=1.0;
uniform float cloud=0.15;
uniform float sunset=0.0;
uniform float drift=0.0;
uniform vec3 sun_dir=vec3(-.4,.6,-.5);
void sky(){
 vec2 uv=SKY_COORDS;uv.x=fract(uv.x+drift);uv.y=min(uv.y*.81,.449);
 float y=max(EYEDIR.y,0.);
 vec3 day=texture(panorama,uv).rgb;
 vec3 grey=texture(storm,uv).rgb;
 vec3 duskcol=texture(dusk,uv).rgb;
 day=day/(1.85+day)*vec3(.64,.83,1.14);grey=grey/(1.2+grey)*.64;
 duskcol=duskcol/(.44+duskcol)*vec3(1.32,1.03,.88);
 vec3 clear=mix(vec3(.49,.64,.82),vec3(.06,.21,.39),smoothstep(.0,.83,y));
 vec3 base=mix(mix(clear,day,.85),duskcol,sunset*.85);
 base=mix(base,grey*vec3(.91,.98,1.05),cloud*.90);
 float sun=max(0.,dot(EYEDIR,normalize(sun_dir)));
 base+=vec3(1.,.73,.44)*(pow(sun,72.)*.52+smoothstep(.99988,.99998,sun)*4.6)*(1.-cloud);
 float star=step(.9991,fract(sin(dot(floor(EYEDIR*740.),vec3(61.32,37.19,12.73)))*4383.757))*smoothstep(.06,.35,y);
 vec3 night=vec3(.009,.019,.041)+base*.031+vec3(star*.67*(1.-cloud));
 COLOR=mix(night,base,daylight)*.84;
}
