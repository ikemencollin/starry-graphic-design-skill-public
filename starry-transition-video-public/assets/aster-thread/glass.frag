#version 330
// Native 1920 x 1080. Positive y runs downwards in the output.
uniform float frame;
uniform sampler2D ink;
out vec4 pixel;

const float TAU=6.28318530718;
const vec3 opal=vec3(.76,1.,.96), lilac=vec3(.68,.65,1.), sea=vec3(.07,.68,.72);
const vec3 salt=vec3(1.,.95,.84), sky=vec3(.42,.8,1.), midnight=vec3(.006,.028,.09);
float t;
float sat(float f) {return clamp(f,0.,1.);}
float sq(float x) {return x*x;}
float norm(vec2 p) {return dot(p,p);}
float bell(float x){return exp(-x*x);}
mat2 rot(float a){float s=sin(a),c=cos(a);return mat2(c,s,-s,c);}
float hash(vec2 p){
    vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float fuzz(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i), hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+vec2(1)),f.x),f.y);
}
float stroke(float d, float width){return 1.-smoothstep(width-.00054,width+.00054,abs(d));}
vec3 glint(vec2 p, float r){
    p/=r;
    float d=length(p);
    float h=pow(abs(p.x)*1.4,.56)+pow(abs(p.y),.56);
    return vec3(1.)*(1.-smoothstep(.5,.5+.025/r*.075,h))
        +sky*(.28*exp(-d*3.)+.16*exp(-d*.9))
        +opal*(.7*exp(-d*3.-abs(p.x)*50.)+.42*exp(-d*4.-abs(p.y)*75.));
}

// Soft underwater rays and drifting, depth-sorted pinpricks.
vec3 water(vec2 p){
    float x=p.x-.44*p.y;
    float f=.58*fuzz(vec2(x*4.,t*.17))+.31*fuzz(vec2(x*17.,t*.13))+.11*fuzz(vec2(x*85.,t*.3));
    vec3 c=midnight+vec3(.018,.042,.088)*(1.+p.y);
    c+=vec3(.03,.55,.5)*(.15+f*.65)*exp(-norm((p-vec2(-.44,-.63))*vec2(1.9,3.3)));
    c+=sky*.48*f*f*exp(-norm((p-vec2(-.36,-.62))*vec2(1.34,2.25)));
    c+=vec3(.1,.14,.48)*exp(-norm((p-vec2(.78,.38))*vec2(1.8,2.7)));
    c+=vec3(.0,.15,.24)*exp(-norm((p-vec2(.48,-.27))*vec2(2.7,3.7)));
    c+=vec3(.18,.52,.57)*exp(-norm((p-vec2(-.65,.43))*vec2(2.3,3.75)));
    c+=vec3(.13,.08,.3)*exp(-norm((p-vec2(.15,.61))*vec2(2.7,4.7)));
    c+=vec3(.05,.12,.24)*exp(-norm((p-vec2(0,-.19))*vec2(5.,6.)));
    c*=.76+.24*smoothstep(.02,.6,length(p));
    return c;
}
vec3 sparks(vec2 p, float layer){
    vec2 u=(p+vec2(.006*t*layer,.016*t*layer))*(11.-layer*1.8)+layer*3.7;
    vec2 b=floor(u), z=fract(u)-.5;
    float h=hash(b), k=hash(b+7.7);
    vec2 off=.69*(vec2(h,k)-.5)+.055*vec2(sin(h*41.+t),cos(k*23.+t*.73));
    float d=length(z-off);
    float power=.02+.92*pow(.5+.5*cos(k*74.+t*(.7+h)),3.);
    float v=(.2*exp(-d*26.)+.8*bell(d/(.006+.009*h)));
    if(layer>2.5) v=.12*bell(d/.065)+.06*bell((d-.056)/.006);
    return mix(lilac,opal,k)*v*power*(.34+.66*smoothstep(.11,.54,length(p)));
}

// Curling sheets of blown glass. Two boundaries, edge dispersion, internal reflections.
vec3 surf(vec2 p, vec3 base, float seed, float lift) {
    float a=p.x, tt=t*.65+seed;
    float center=.434+.099*sin(3.46*a-.62*tt)+.072*sin(5.1*a+.39*tt+.6)
        +.084*a +.016*cos(a*8.-tt)+lift;
    float breadth=.075+.013*cos(a*11.+tt)+.053*cos(a*4.5-tt*.38);
    // Sweep around the byline even at the highest point in the swell.
    center+=.10*(1.-smoothstep(.15,.56,abs(a)));
    float d=p.y-center;
    float h=d/breadth;
    float rim=abs(d)-breadth;
    vec3 hue=mix(lilac,opal,.5+.5*sin(a*5.-tt*1.2));
    float shine=sq(.5+.5*sin(7.3*a+tt*.67+2.9*h));
    vec3 c=base;
    if(rim<0.){
        float n=asin(clamp(h,-1.,1.));
        float phase=n*5.+a*2.6+1.43*cos(a*3.+tt)+tt*.8;
        vec3 film=.5+.5*cos(vec3(0.,1.8,3.6)+phase*1.59);
        vec3 reflectance=mix(vec3(.01,.075,.15),mix(sea,sky,.54),.5+.42*sin(phase));
        reflectance+=hue*.52*pow(abs(h),5.)+film*.15*shine;
        reflectance+=vec3(.85)*pow(.5+.5*cos(phase*1.5+tt),34.)*shine;
        reflectance+=.13*hue*pow(.5+.5*cos(n*72.+a*13.+tt*2.),16.);
        c=mix(c,reflectance,.38+.36*abs(h));
    }
    c+=hue*(.34+.56*shine)*(stroke(rim,.00066)+.42*bell(rim/.004)+.27*bell(rim/.022));
    c+=salt*stroke(rim-.004,.00044)*.64*shine;
    c+=sea*stroke(rim-.014,.00038)*.7;
    c+=sky*stroke(rim-.019,.00032)*.5;
    return c;
}

// Analytic sphere normals and reflections of a stylized studio environment.
vec3 pearl(vec2 p, vec3 base, float radius){
    vec2 v=p/radius; float r=length(v);
    vec3 c=base+sky*.165*exp(-r*1.4);
    if(r>1.+.001/radius)return c;
    vec3 n=vec3(v,sqrt(max(0.,1.-r*r)));
    vec3 l=normalize(vec3(-.46,-.72,.48));
    vec3 s=mix(vec3(.16,.23,.44),vec3(.83,1.,.97),.5+.5*dot(n,l));
    s+=vec3(.37,.19,.22)*pow(max(0.,dot(n,normalize(vec3(.48,.75,.44)))),4.);
    s+=.096*cos(vec3(.1,2.,4.)+n.y*5.+n.z*7.+n.x*2.);
    s=mix(s,vec3(1.),pow(1.-n.z,2.));
    s+=.59*pow(max(0.,dot(n,normalize(vec3(-.38,-.51,.76)))),23.);
    s+=.27*pow(max(0.,dot(n,normalize(vec3(.78,.55,.25)))),70.);
    return mix(c,s,1.-smoothstep(1.-.0006/radius,1.+.0006/radius,r));
}

// A rotating faceted bipyramid. Each side is a projected triangular facet.
vec3 crystal(vec2 p, vec3 base, float scale, float angle){
    vec2 v=p/scale;
    float side=sign(v.y), halfHeight=side>0. ? 1.07 : .91;
    float height=abs(v.y)/halfHeight;
    float x=v.x/(.62*max(.001,1.-height));
    vec3 c=base+.24*sky*exp(-length(v)*2.15);
    if(height>1. || abs(x)>1.)return c;
    for(int i=0;i<8;i++){
        float a=angle+float(i)*TAU/8.;
        float l=sin(a),r=sin(a+TAU/8.);
        if(x<l || x>r || r<=l)continue;
        float u=(x-l)/(r-l),m=a+TAU/16.;
        vec3 normal=normalize(vec3(sin(m),side*.54,cos(m)));
        vec3 ref=reflect(vec3(0,0,-1),normal);
        float phase=ref.x*4.+ref.y*2.5+v.x*2.2-v.y*1.9;
        float line=abs(fract(phase*.36+.5)-.5);
        vec3 tint=mix(vec3(.025,.21,.39),sea,.5+.5*cos(phase*1.7));
        tint=mix(tint,lilac,.38+.36*sin(phase*2.4));
        vec3 inner=mix(tint*.54,opal,.5+.45*cos(phase*1.9+u*.4));
        if(u<height)inner=tint*.74+.53*sky*sq(sin(phase*2.2));
        if(u>1.-height)inner=mix(tint,salt,.5+.4*sin(phase*2.));
        inner+=.54*salt*bell(line/.062);
        inner+=.69*opal*bell((min(r-x,x-l)*scale*(1.-height))/.0012);
        inner+=.51*salt*bell(p.y/.0011);
        inner+=.08*cos(vec3(0.,2.,4.)+phase*3.1);
        c=inner;
        break;
    }
    return c;
}

vec3 crest(vec2 p,vec3 c,float scale){
    vec2 q=p/scale;
    for(int i=0;i<3;i++){
        float a=float(i)*1.047+t*.15;
        vec2 v=rot(a)*q;
        float d=(length(v*vec2(1.,2.65))-.124)/max(1.,length(normalize(v*vec2(1.,2.65))*vec2(1.,2.65)));
        c+=(i==0 ? salt:opal)*(.42*stroke(d*scale,.00068)+.1*bell(d/.003));
        float j=t*(.55+.085*float(i))+float(i)*2.2;
        vec2 b=rot(-a)*vec2(.124*cos(j),.04679*sin(j));
        c=pearl(p-scale*b,c,scale*(.005+.0015*float(i)));
    }
    c=crystal(p,c,scale*.082,t*.63);
    c+=glint(p+vec2(0,.075*scale),.025*scale*(1.+.28*cos(t*2.9)));
    c+=glint(p-vec2(0,.088*scale),.014*scale);
    return c;
}

vec3 rules(vec2 p, float y, float inside, float outside){
    vec2 a=vec2(abs(p.x),p.y-y);
    vec3 c=sky*.83*stroke(a.y,.00049)*(1.-smoothstep(inside,outside,a.x))*step(inside,a.x);
    c+=glint(a-vec2(inside-.015,0),.019);
    return c;
}


// Concert titles are authored in screen pixels, with the optical axis at (960,540).
uniform sampler2D portrait, badge, border, plaque;
uniform float cropZoom;
uniform vec2 focus;
const vec3 pearlWhite=vec3(1.,.99,.91);
vec2 screenSize=vec2(1920.,1080.);
float interval(float x,float a,float b){return smoothstep(a,b,x);}
float stepsBeat(float n){return exp(-.029*sq(mod(n+7.5,15.)-7.5));}
float boxAA(vec2 xy,vec2 halfSize){
    vec2 delta=abs(xy)-halfSize;
    return 1.-smoothstep(-.7,.7,max(delta.x,delta.y));
}
vec4 art(sampler2D layer,vec2 offset,float width){
    vec2 native=vec2(textureSize(layer,0));
    vec2 extent=vec2(width,width*native.y/native.x);
    vec2 uv=offset/extent+.5;
    vec4 v=texture(layer,uv);
    v.a*=boxAA(offset,.5*extent);
    return v;
}
vec3 enamel(vec3 under,vec4 a,float beam){
    float bright=smoothstep(.045,.5,max(a.r,a.g));
    vec3 over=a.rgb*vec3(1.10,1.13,1.16)+opal*bright*beam*.49;
    return mix(under,over,a.a);
}
vec3 invitation(vec2 xy,vec3 col,float n,float beat){
    float land=interval(n,167.,181.);
    float enter=interval(n,166.,176.);
    float fade=interval(n,316.,330.);
    float pressure=1.-land;
    float push=1.+.04*pressure+.007*bell((n-182.)/3.)-.045*fade;
    vec2 local=(xy-vec2(960.,505.+32.*pressure))/push;
    vec3 c=col;
    float frameWidth=1198.;
    vec2 size=vec2(frameWidth,frameWidth*987./1508.);
    vec2 ev=abs(local)-size*vec2(.469,.45);
    float e=max(ev.x,ev.y);
    c=mix(c,midnight,.62*(1.-smoothstep(0.,86.,e)));
    c+=sky*.37*bell((e-21.)/26.)*(.4+.20*beat);
    // A rectangular photo plane. Both axes use the same fit scale.
    vec2 dims=vec2(1092.,666.);
    vec2 coord=local-vec2(0.,15.);
    vec2 actual=vec2(textureSize(portrait,0));
    float fit=max(dims.x/actual.x,dims.y/actual.y)*cropZoom;
    vec2 sampleSize=dims/(actual*fit);
    vec2 uv=coord/(actual*fit)+sampleSize*.5+(1.-sampleSize)*focus;
    vec3 shot=texture(portrait,uv).rgb;
    shot*=1.-.27*smoothstep(.38,.71,length(coord/dims));
    shot*=1.-.18*interval(coord.y,222.,339.);
    float inner=boxAA(coord,dims*.5);
    c=mix(c,shot,inner);
    // Reflections stay on the cast metal. Never sweep a flare over a face.
    float shine=bell((local.x-.40*local.y-mix(-900.,900.,interval(n,181.,223.)))/105.);
    vec4 rim=art(border,local,frameWidth);
    c=enamel(c,rim,shine);
    float crestLift=1.-interval(n,172.,187.);
    vec2 top=local-vec2(0.,-357.-53.*crestLift);
    vec4 logo=art(badge,top,416.);
    c=mix(c,midnight,.5*logo.a*interval(n,174.,185.));
    vec4 under=art(badge,top-vec2(0.,6.),419.);
    c=mix(c,midnight,.89*under.a*interval(n,174.,185.));
    logo.a*=interval(n,174.,185.);
    c=enamel(c,logo,.22+.38*beat+shine);
    float plateIn=interval(n,175.,193.);
    float pop=bell((n-194.)/3.7);
    vec2 lower=(local-vec2(0.,371.+(1.-plateIn)*112.-pop*6.))/(1.-.11*(1.-plateIn)+pop*.008);
    vec4 frameName=art(plaque,lower,1340.);
    float gloss=bell((lower.x+.42*lower.y-mix(-730.,730.,interval(n,190.,235.)))/119.);
    c=mix(c,midnight,.85*plateIn*art(plaque,lower-vec2(0.,8.),1344.).a);
    frameName.a*=plateIn;
    c=enamel(c,frameName,gloss);
    float nameIn=interval(n,179.,195.);
    vec2 nameUV=(lower+vec2(960.,876.-(1.-nameIn)*20.))/screenSize;
    float text=texture(ink,nameUV).b;
    vec3 mother=mix(salt,vec3(.73,.961,1.),smoothstep(-35.,56.,lower.y))+.38*gloss;
    c=mix(c,mother,text*nameIn);
    for(int i=0;i<2;i++){
        float signX=-1.+float(i)*2.;
        c+=glint((lower-vec2(signX*646.,0.))/1080.,.018+.018*beat)*plateIn;
        c+=glint((local-vec2(signX*554.,-344.))/1080.,.033+.026*sq(sin(t*2.3+signX)));
        c+=glint((top-vec2(signX*181.,-17.))/1080.,.015+.022*beat)*(1.-crestLift);
    }
    return mix(col,c,enter);
}

vec3 shade(vec2 frag,float moment){
    float n=moment;
    t=moment/30.;
    vec2 uv=frag/screenSize;
    vec2 p=(uv-.5)*vec2(16./9.,1.);
    float first=interval(n,1.,19.)*(1.-interval(n,68.,87.));
    float second=interval(n,89.,100.)*(1.-interval(n,169.,179.));
    float third=interval(n,163.,184.);
    float reveal=interval(n,89.,100.);
    float pulse=bell((n-90.)/5.3);
    float beat=stepsBeat(n);
    vec3 c=water(p);
    for(int i=1;i<=3;i++)c+=sparks(p,float(i));
    float lift=.075*sin(t*.72+.3)-.07*pulse;
    c=surf(vec2(p.x,p.y),c,1.48,.048+lift);
    c=surf(-p,c,3.35,.043-.4*lift);
    c=surf(vec2(p.x,-p.y),c,.39,.14+lift*.5);
    c=surf(vec2(-p.x,p.y),c,4.15,.155-lift*.55);

    // Elliptical orbit, twin turning points and floating pearls.
    for(int i=0;i<2;i++){
        float k=float(i);
        vec2 q=rot(.22*sin(.27*t+k*3.4)+.14*(k-.5))*p;
        float d=length(q*vec2(1.,1.88+.13*k))-.825+.026*k;
        c+=mix(opal,salt,k)*(.43*stroke(d,.00075)+.045*bell(d/.008));
        float a=.53*sin(.46*t+.29*k)+k*3.14+.34;
        vec2 pearlCtr=vec2((.825-.026*k)*cos(a),(.825-.026*k)*sin(a)/(1.88+.13*k));
        c=pearl(q-pearlCtr,c,.023+.006*k);
        c+=glint(q-pearlCtr+vec2(.009,.014),.021);
        c=pearl(q-vec2((.825-.026*k)*cos(a-.12),(.825-.026*k)*sin(a-.12)/(1.88+.13*k)),c,.007);
    }
    c=pearl(p-vec2(-.627+.045*cos(.55*t),.284+.053*sin(.5*t)),c,.038);
    c=pearl(p-vec2(.603+.045*sin(.57*t),-.28-.046*cos(.67*t)),c,.035);
    c=pearl(p-vec2(-.522+.013*sin(.33*t),.354+.038*sin(.49*t)),c,.015);
    c=pearl(p-vec2(.506+.025*sin(.64*t),-.328-.046*cos(.47*t)),c,.009);

    // The calm center holds the lettering across all three acts.
    float quiet=1.-smoothstep(.04,.22,abs(p.y-.047));
    c=mix(c,midnight,.72*quiet*(1.-smoothstep(.57,.82,abs(p.x))));

    float opening=interval(n,0.,20.);
    float zoom=interval(n,68.,90.);
    vec2 center=vec2(0.,-.338+.009*sin(t*1.53));
    float scale=(.56+.196*opening)*(1.-.17*second);
    c=mix(c,vec3(c.r*.73,c.g*1.23,c.b*.92),.73*third);
    c=mix(c,vec3(c.r*1.76,c.g*.90,c.b*1.13),.68*second);
    // A flare passes along each orbit once during the cue.
    for(int i=0;i<2;i++){
        float k=float(i);
        float angle=.22*sin(.27*t+k*3.4)+.14*(k-.5);
        float phi=t*.67+k*3.14+1.52;
        vec2 center=vec2((.825-.026*k)*cos(phi),(.825-.026*k)*sin(phi)/(1.88+.13*k));
        float radius=.008+.043*sq(.5+.5*sin(t*3.+k*1.67));
        c+=glint(rot(angle)*p-center,radius);
    }

    vec2 point=mix(center,vec2(0.,-.212),reveal)+vec2(0.,.333*pow(zoom,4.)*(1.-reveal));
    float burst=pow(zoom,8.)*(1.-reveal);
    c=crest(p-point,c,scale+10.5*burst);
    c+=rules(p,.2731,.385,.64)*first+rules(p,.1417,.067,.363)*second;
    c+=sky*(.025+.034*beat)*smoothstep(.42,.75,length(p));
    float beam=p.x-.29*p.y-(mod(t+.41,2.65)*1.09-1.26);
    if(n<88.){
        vec2 delta=frag-vec2(960.,531.+36.*sq(1.-first));
        float wd=1140.+57.*interval(n,0.,78.);
        vec4 id=art(badge,delta,wd);
        c=mix(c,midnight,.8*art(badge,delta-vec2(0.,10.),wd+12.).a*first);
        id.a*=first;
        c=enamel(c,id,1.15*bell(beam/.10)+.20*beat);
        c+=glint((delta-vec2(-.402*wd,-.08*wd))/1080.,.057*(.75+.45*cos(4.*t)))*first;
        c+=glint((delta-vec2(.397*wd,-.073*wd))/1080.,.049*(.75+.45*sin(4.*t)))*first;
        c=mix(c,pearlWhite,texture(ink,uv-vec2(0.,.035*sq(1.-first))).r*first);
    }
    if(n>=86. && n<185.){
        vec3 face=mix(salt,vec3(.68,.92,1.),smoothstep(-.076,.113,p.y))+.43*bell(beam/.113);
        vec2 txt=uv+vec2(0.,.040*sq(1.-second));
        c=mix(c,face,texture(ink,txt).g*second);
        c+=.075*opal*bell(beam/.09)*quiet*second;
    }
    // Rotating crystal at the first accent, then a light curtain on the downbeat.
    c=mix(c,opal,pulse*.53);
    c+=salt*.095*bell((n-90.)/4.2);
    if(n>=156.){
        float wipe=3.3*interval(n,160.,199.)-1.65;
        float path=p.x+.19*p.y+.064*sin(p.y*5.8+t)-wipe;
        float mixValue=(1.-smoothstep(-.12,.10,path));
        if(n>=166.) c=mix(c,invitation(frag,c,n,beat),mixValue);
        if(n<=199.){
            vec2 q=vec2(p.y,-path+.48);
            c=surf(q,c,1.56,.02);
            c=surf(q,c,3.12,.07);
            c=mix(c,opal,bell(path/.204)*.78);
            c+=salt*.45*bell(path/.047);
        }
    }
    if(n>=310.){
        // The final glissando contracts to a pearl before the switch to stage.
        float exit=interval(n,311.,342.);
        float dist=length(p*vec2(.88,1.));
        float edge=1.14*(1.-exit);
        float rim=bell((dist-edge)/.035);
        float tail=interval(n,337.,353.);
        vec3 deepBlue=midnight*1.5+sky*.10*bell(dist/.22);
        c=mix(c,deepBlue,smoothstep(-.09,.09,dist-edge));
        c+=mix(opal,salt,exit)*(.35*rim+.75*bell((dist-edge)/.006))*(1.-tail);
        c+=glint(p,.125)*interval(n,334.,340.)*(1.-tail);
        c*=1.-interval(n,340.,354.);
    }
    c+=vec3((hash(frag)-.5)*.011)*(1.-interval(n,340.,354.));
    return clamp(c,0.,1.);
}
void main(){
    // A rotated pixel grid integrates moving highlights over half a frame.
    vec3 sum=shade(gl_FragCoord.xy+vec2(-.375, .125),frame-.1875);
    sum+=shade(gl_FragCoord.xy+vec2(-.125,-.375),frame-.0625);
    sum+=shade(gl_FragCoord.xy+vec2( .125, .375),frame+.0625);
    sum+=shade(gl_FragCoord.xy+vec2( .375,-.125),frame+.1875);
    pixel=vec4(.25*sum,1.);
}
