// Draws the arena: a floor of blocks, things made of stacked sprites, and flying blood. Knows nothing of the rules.
// One cell of the grid is one unit. x runs right, y up, z towards the person.
const LAYERS = 36, SIDE = 44, PARTS = 1400, WAVES = 8
const gl = scene.getContext('webgl2', { antialias: false, alpha: false, desynchronized: true, preserveDrawingBuffer: SHOTS })

const program = (v, f) => {
  const p = gl.createProgram()
  for (const [kind, text] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) {
    const s = gl.createShader(kind); gl.shaderSource(s, '#version 300 es\nprecision highp float;' + text); gl.compileShader(s)
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s)
  }
  gl.linkProgram(p); const at = {}
  return { use() { gl.useProgram(p) }, at: n => at[n] ??= gl.getUniformLocation(p, n) }
}

// The studio light of the film, so that the blood looks the same there and here.
const WET = `
vec3 studio(vec3 d){float w=smoothstep(0.,.16,.36-abs(d.x+.46))*smoothstep(0.,.16,.34-abs(d.y-.52))*smoothstep(-.1,.3,d.z);
 float s=smoothstep(0.,.1,.12-abs(d.x-.86))*smoothstep(0.,.5,.75-abs(d.y-.05));return vec3(.05)+vec3(1.5,1.42,1.42)*w+vec3(1.1,.3,.36)*s;}
vec3 wet(vec3 n,vec3 deep,vec3 lit){float l=max(dot(n,vec3(-.48,.62,.62)),0.),e=1.-max(n.z,0.);
 return mix(deep,lit,l*.95+.05)+lit*.6*e*e*.5+studio(vec3(2.*n.z*n.xy,2.*n.z*n.z-1.))*(.55+.09+.75*e*e*e*e*e)*.6;}`

const sky = program(`out vec2 p;void main(){p=vec2(gl_VertexID%2,gl_VertexID/2)*4.-1.;gl_Position=vec4(p,.9999,1.);}`, `
in vec2 p;out vec4 o;uniform float deep;uniform float t;uniform float hurt;
float h(vec2 q){return fract(sin(dot(q,vec2(127.1,311.7)))*43758.5453);}
void main(){float d=length((p-vec2(.7,.8))*vec2(.55,.5));vec3 c=mix(vec3(.043,.02,.024),vec3(.23,.027,.063),pow(max(1.-d,0.),1.6));
 // Far rain, only once the floor is gone.
 for(int i=0;i<3;i++){float k=float(i),s=22.+16.*k;vec2 q=vec2(p.x*s,p.y*1.1+t*(1.1+.5*k)+h(vec2(floor(p.x*s),k))*9.);float a=h(vec2(floor(q.x),floor(q.y)+k*7.));
  float f=fract(q.y);c+=deep*vec3(.6,.03,.08)*step(.9,a)*smoothstep(.72,1.,f)*step(f,.985)*smoothstep(.12,.0,abs(fract(q.x)-.5)-.04)*.55;}
 o=vec4(c+vec3(.35,0.,.02)*hurt*(.4+dot(p,p)*.35),1.);}`)

// Each block gets its height and its light from the waves that run through the floor. `push` is how far the dent has come from the middle.
const floor = program(`
uniform mat4 cam;uniform float push,depth,t;uniform vec4 wave[${WAVES}];uniform sampler2D stain;uniform float open;
out vec2 uv;out float up,lit,red,in_;out vec2 at;flat out float side;
void main(){int i=gl_InstanceID;vec2 c=vec2(i%${SIDE},i/${SIDE})-${SIDE / 2 - .5};
 float r=length(c),y=0.;lit=0.;
 float k=smoothstep(-2.5,2.5,push-r);y-=depth*k;y+=1.6*exp(-pow((push-r-.5)/2.2,2.))*step(.01,push)*(1.-smoothstep(22.,34.,push));lit+=1.1*exp(-pow((push-r)/1.6,2.))*step(.01,push);
 y-=open*.018*max(r-9.,0.)*max(r-9.,0.)*(1.-.35*sin(c.x*1.7+c.y*2.3+t*.7));
 for(int w=0;w<${WAVES};w++){float a=t-wave[w].z;if(a<0.||a>1.4)continue;float d=length(c-wave[w].xy)-a*13.;float g=exp(-d*d*.55)*exp(-a*3.2)*wave[w].w;y+=g*.55;lit+=g*1.3;}
 bool in16=max(abs(c.x),abs(c.y))<8.;in_=in16?1.:open*smoothstep(1.,3.,push-r);
 red=texelFetch(stain,ivec2(i%${SIDE},i/${SIDE}),0).r;
 int v=gl_VertexID,f=v/6;vec2 q=vec2[](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,0),vec2(1,1),vec2(0,1))[v%6];uv=q;side=f==0?0.:float(f);vec2 e=q-.5;float g=.5-.02*open;
 vec3 p=f==0?vec3(e.x*2.*g,0.,e.y*2.*g):f==1?vec3(e.x*2.*g,-q.y*2.4,g):f==2?vec3(g,-q.y*2.4,e.x*2.*g):vec3(-g,-q.y*2.4,e.x*2.*g);up=y;at=c+p.xz;
 gl_Position=in_<.01?vec4(2.,2.,2.,1.):cam*vec4(p+vec3(c.x,y,c.y),1.);}`, `
in vec2 uv;in float up,lit,red,in_;in vec2 at;flat in float side;out vec4 o;uniform float open,t;uniform vec3 spot[8];
void main(){vec2 d=min(uv,1.-uv);float w=fwidth(uv.x)*.5,line=1.-smoothstep(w,w*2.2,side==0.?min(d.x,d.y):min(d.x,uv.y));
 vec3 top=mix(vec3(.043,.02,.024),vec3(.070,.020,.030)+vec3(.13,.012,.030)*exp(-dot(at-vec2(3.,-7.),at-vec2(3.,-7.))*.010)+vec3(.05,.004,.01)*(uv.y-.5),open)+vec3(.24,.0,.02)*red,edge=mix(vec3(.172,.07,.09),vec3(.34,.05,.09)+vec3(.34,.05,.08)*exp(-dot(at,at)*.008),open);
 vec3 c=side==0.?mix(top,edge,line):mix(vec3(.16,.018,.035)*(1.-uv.y),edge*.6,line*(1.-uv.y));
 float shade=1.,glow=0.;for(int i=0;i<8;i++){vec2 e=(at-spot[i].xy)/max(spot[i].z,.001);float d=dot(e,e);shade*=1.-.8*exp(-d*2.2);glow+=exp(-d*.5)*step(.01,spot[i].z);}if(side==0.)c=c*shade+vec3(.10,.008,.018)*glow*open*shade;
 o=vec4(mix(vec3(.03,.01,.014),c+vec3(.85,.07,.13)*lit*(side==0.?.55:.8),in_),1.);}`)

// A thing is LAYERS flat sprites, one behind the other. Each one is a cut through the thing, drawn in coarse dots.
const thing = program(`
uniform mat4 cam,me;uniform float thick;out vec3 q;void main(){vec2 c=vec2[](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1))[gl_VertexID];
 float k=1.-(float(gl_InstanceID)+.5)/${LAYERS}.*2.;q=vec3(c*1.02,k);gl_Position=cam*me*vec4(q.xy,k*.72*thick,1.);}`, `
in vec3 q;out vec4 o;uniform int kind;uniform float thick,flash,seed;uniform vec3 deep,lit,eye;${WET}
void main(){float N=mix(200.,30.,thick);vec3 p=vec3((floor(q.xy*N)+.5)/N,q.z*.72);vec3 n;float f;
 if(kind==0){float y=p.y,h=max((1.-y)*.5,0.),m=h*sqrt(h),w=(1.-y*y)*m;f=w-p.x*p.x-p.z*p.z*thick;n=vec3(2.*p.x,2.*y*m+(1.-y*y)*.75*sqrt(h),2.*p.z);}
 else if(kind==1){vec3 a=abs(p)/vec3(.66,.66,.66);f=1.-max(max(a.x,a.y),a.z);n=pow(a,vec3(9.))*sign(p);}
 else{f=.56-dot(p,p);n=p;}
 if(f<0.)discard;n=normalize(n+vec3(0,0,.0001));
 vec3 flat_=mix(vec3(.878,.133,.227),vec3(1.,.6,.65),step(length((p.xy-vec2(-.28,-.32))*vec2(1.9,1.)),.24));
 vec3 c=wet(n,deep,lit);
 vec2 e=(p.xy-vec2(0.,-.26))/.44;float r=dot(e,e);
 if(thick>.5&&r<1.&&p.z>0.&&eye.z>.02){float gap=eye.z*.94*sqrt(max(1.-e.x*e.x,0.))-abs(e.y);
  if(gap>0.){vec3 v=vec3(e,sqrt(1.-r)),g=vec3(eye.xy,sqrt(max(1.-dot(eye.xy,eye.xy),0.)));float off=sqrt(max(1.-pow(dot(v,g),2.),0.)),l=.55+.45*max(dot(v,vec3(-.48,.62,.62)),0.);
   float turn=atan(e.y-eye.y,e.x-eye.x);vec3 w=mix(vec3(1.,.94,.92),vec3(.72,.05,.08),smoothstep(.7,1.,off)*step(.75,sin(turn*9.+sin(off*17.))))*l;
   vec3 i=mix(vec3(1.,.36,.16),vec3(.6,.02,.05),smoothstep(.2,.5,off))*(.74+.26*sin(turn*22.));i=mix(vec3(.02,0.,.01),i,step(.25,off));
   c=mix(mix(i,vec3(.12,0.,.02),step(.5,off)),w,step(.57,off));c+=step(length(e-vec2(-.34,.36)),.17);c*=.5+.5*smoothstep(0.,.25,gap);}
  else if(gap>-.09)c*=.35;}
 o=vec4(mix(mix(flat_,c,smoothstep(.1,.6,thick)),vec3(1.),flash),1.);}`)

const spray = program(`layout(location=0)in vec4 a;layout(location=1)in vec4 b;uniform mat4 cam;uniform float high;out vec3 c;
void main(){c=b.rgb;gl_Position=cam*vec4(a.xyz,1.);gl_PointSize=a.w<=0.?0.:max(a.w*high/gl_Position.w,1.);}`, `
in vec3 c;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;o=vec4(c*(1.2-.5*p.y),1.);}`)

const none = gl.createVertexArray(), bits = gl.createVertexArray(), room = gl.createBuffer(), drops = new Float32Array(PARTS * 8)
gl.bindVertexArray(bits); gl.bindBuffer(gl.ARRAY_BUFFER, room); gl.bufferData(gl.ARRAY_BUFFER, drops.byteLength, gl.DYNAMIC_DRAW)
for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, i * 16) }
const stains = new Uint8Array(SIDE * SIDE), stain = gl.createTexture()
gl.bindTexture(gl.TEXTURE_2D, stain); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1)
for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST)

// Matrices, column by column.
const times = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o }
const FOV = 35 * Math.PI / 180
/** Looks at (x, y, z) from `far` away. `pitch` is a quarter turn when it looks straight down. */
function camera({ x, y, z, far, pitch, yaw }) {
  const f = 1 / Math.tan(FOV / 2), near = .5, end = 200, a = scene.width / scene.height
  const lens = [f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, (end + near) / (near - end), -1, 0, 0, 2 * end * near / (near - end), 0]
  const [cp, sp, cy, sy] = [Math.cos(pitch), Math.sin(pitch), Math.cos(yaw), Math.sin(yaw)]
  const view = [cy, -sy * sp, sy * cp, 0, 0, cp, sp, 0, -sy, -cy * sp, cy * cp, 0, 0, 0, -far, 1]
  return times(lens, times(view, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, -y, -z, 1]))
}
/** Where a place of the world lies on the page, and how large one unit is there. */
function project(cam, x, y, z) {
  const w = cam[3] * x + cam[7] * y + cam[11] * z + cam[15]
  const px = (cam[0] * x + cam[4] * y + cam[8] * z + cam[12]) / w, py = (cam[1] * x + cam[5] * y + cam[9] * z + cam[13]) / w
  return { x: (px + 1) / 2 * innerWidth, y: (1 - py) / 2 * innerHeight, unit: innerHeight / 2 / Math.tan(FOV / 2) / w, w }
}
/** The place, turn (`yaw`), lean (`lean`, a quarter turn lies flat) and size of a thing. */
function placed({ x, y, z, yaw, lean, wide, high }) {
  const [cy, sy, cl, sl] = [Math.cos(yaw), Math.sin(yaw), Math.cos(lean), Math.sin(lean)]
  return [cy * wide, 0, -sy * wide, 0, -sy * sl * high, cl * high, -cy * sl * high, 0, sy * cl * wide, sl * wide, cy * cl * wide, 0, x, y, z, 1]
}

const SKINS = { blood: [[.2, 0, .02], [.9, .03, .1]], ice: [[.02, .1, .25], [.12, .5, .95]], acid: [[.02, .16, .04], [.25, .78, .16]] }
function paint({ cam, t, push, depth, open, waves, things, spots, parts, hurt }) {
  if (scene.width !== innerWidth || scene.height !== innerHeight) { scene.width = innerWidth; scene.height = innerHeight }
  gl.viewport(0, 0, scene.width, scene.height); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.bindVertexArray(none)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, SIDE, SIDE, 0, gl.RED, gl.UNSIGNED_BYTE, stains)
  floor.use(); gl.uniformMatrix4fv(floor.at('cam'), false, cam); for (const [k, v] of Object.entries({ push, depth, t, open })) gl.uniform1f(floor.at(k), v)
  gl.uniform4fv(floor.at('wave'), waves); gl.uniform3fv(floor.at('spot'), spots); gl.drawArraysInstanced(gl.TRIANGLES, 0, 24, SIDE * SIDE)
  thing.use(); gl.uniformMatrix4fv(thing.at('cam'), false, cam)
  for (const o of things) {
    const [deep, lit] = SKINS[o.skin]
    gl.uniformMatrix4fv(thing.at('me'), false, placed(o)); gl.uniform1i(thing.at('kind'), o.kind); gl.uniform1f(thing.at('thick'), o.thick); gl.uniform1f(thing.at('flash'), o.flash)
    gl.uniform3fv(thing.at('deep'), deep); gl.uniform3fv(thing.at('lit'), lit); gl.uniform3fv(thing.at('eye'), o.eye); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, LAYERS)
  }
  // Last, because then the card paints only what is left of it.
  sky.use(); gl.uniform1f(sky.at('deep'), open); gl.uniform1f(sky.at('t'), t); gl.uniform1f(sky.at('hurt'), hurt); gl.depthFunc(gl.LEQUAL); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.depthFunc(gl.LESS)
  parts.forEach((p, i) => drops.set([p.x, p.y, p.z, p.r * p.life, ...p.colour, 1], i * 8)); drops.fill(0, parts.length * 8)
  spray.use(); gl.uniformMatrix4fv(spray.at('cam'), false, cam); gl.uniform1f(spray.at('high'), scene.height / Math.tan(FOV / 2))
  gl.bindVertexArray(bits); gl.bindBuffer(gl.ARRAY_BUFFER, room); gl.bufferSubData(gl.ARRAY_BUFFER, 0, drops); gl.drawArrays(gl.POINTS, 0, parts.length)
}
