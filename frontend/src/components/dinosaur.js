import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

// Local coordinates: the nose points along +X, the feet rest at Y=0.
export function createDinosaur(canvas) {
  const gl = canvas.getContext("webgl2", {alpha:true,antialias:true});
  if (!gl) return null;
  const renderer = new THREE.WebGLRenderer({canvas,context:gl,alpha:true,antialias:true});
  renderer.setSize(560,560,false);
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-2.08,2.08,2.08,-2.08,.1,50);
  camera.position.set(5.4,3.45,10);
  camera.lookAt(0,1.97,0);
  scene.add(new THREE.HemisphereLight(0xfff8e8,0x9ebe91,1.85));
  const key = new THREE.DirectionalLight(0xfff2d5,2.35);
  key.position.set(5,8,4);
  const rim = new THREE.DirectionalLight(0xffe5ad,3.1);
  rim.position.set(-4,5,-4);
  scene.add(key,rim);
  const body = new THREE.Group();
  scene.add(body);
  const head = new THREE.Group();
  head.position.set(.18,2.31,0);
  body.add(head);
  const material = (color,roughness=.65) => new THREE.MeshStandardMaterial({color,roughness});
  const skin = material(0x52b568), belly = material(0xffe3a4), ridge = material(0xff7432);
  const dark = material(0x112e24,.28), freckle = material(0x238151), tooth = material(0xfffae4);
  const sphere = new THREE.SphereGeometry(1,40,28);
  function part(parent,geometry,mat,x,y,z) {
    const mesh = new THREE.Mesh(geometry,mat);
    mesh.position.set(x,y,z);
    parent.add(mesh);
    return mesh;
  }
  function oval(parent,mat,x,y,z,w,h,d) {
    const mesh = part(parent,sphere,mat,x,y,z);
    mesh.scale.set(w,h,d);
    return mesh;
  }
  function rounded(parent,mat,x,y,z,w,h,d,r) {
    return part(parent,new RoundedBoxGeometry(w,h,d,8,r),mat,x,y,z);
  }
  // Rings follow the changing tangent, keeping the taper continuous at the tip.
  const path = new THREE.CatmullRomCurve3([[-.30,1,0],[-.94,.83,0],[-1.55,.78,0],[-2.02,.98,0],[-2.33,1.34,0]].map(p=>new THREE.Vector3(...p)));
  const tail = new THREE.TubeGeometry(path,40,1,32,false);
  const { position } = tail.attributes;
  for(let i=0;i<=40;i++){
    const p = path.getPointAt(i/40);
    const radius = .56*(1-i/40)+.014;
    for(let j=0;j<=32;j++){
      const k = i*33+j;
      const v = new THREE.Vector3().fromBufferAttribute(position,k).sub(p).multiplyScalar(radius).add(p);
      position.setXYZ(k,v.x,v.y,v.z);
    }
  }
  tail.computeVertexNormals();
  part(body,tail,skin,0,0,0);
  oval(body,skin,-.14,1.13,0,.85,1.03,.74).rotation.z=-.22;
  oval(body,belly,.27,1.04,.08,.52,.78,.61).rotation.z=-.09;
  oval(body,skin,.09,1.84,0,.62,.7,.62);
  function plate(parent,x,y,r,angle) {
    const plate = oval(parent,ridge,x,y,0,r*.72,r,r*.54);
    plate.rotation.z=angle;
  }
  plate(body,-.75,1.75,.32,.72);
  plate(body,-1,1.39,.25,.64);
  plate(body,-1.34,1.16,.2,.35);
  plate(body,-1.69,1.035,.17,.2);
  plate(body,-2,1.09,.12,.12);
  for(const side of [-1,1]) {
    oval(body,skin,-.23,.64,.49*side,.47,.57,.4);
    rounded(body,skin,-.05,.235,.51*side,.94,.45,.65,.215);
    for(const z of [-.18,0,.18]) oval(body,belly,.37,.16,side*.51+z,.103,.099,.082);
    oval(body,skin,.36,1.23,side*.647,.19,.38,.17).rotation.z=.87;
    oval(body,skin,.61,1.035,side*.67,.19,.16,.155);
    for(const z of [-.06,.06]) oval(body,belly,.76,1.01,side*.67+z,.075,.055,.055);
  }
  for(const [x,y,r] of [[-.38,1.27,.104],[-.60,1.12,.066],[-.44,1.05,.054]]) {
    const z = .74*Math.sqrt(1-((x+.14)/.85)**2-((y-1.13)/1.03)**2);
    oval(body,freckle,x,y,z,r,r,.04);
  }
  // Lower jaw, cheek and broad rounded snout.
  rounded(head,skin,0,.26,0,1.92,1.73,1.82,.77);
  const jaw = rounded(head,belly,.83,-.32,0,1.9,.59,1.49,.29);
  const mouth = rounded(head,dark,1.02,-.137,0,1.62,.19,1.515,.093);
  // Round the corners of the opening as the lower jaw drops.
  const lips = mouth.geometry.attributes.position;
  const openMouth = lips.clone();
  for (let i=0;i<lips.count;i++) {
    const edge = (lips.getZ(i)/.758)**2;
    openMouth.setY(i,lips.getY(i)*(1-.72*edge)+.035*edge);
  }
  mouth.geometry.morphAttributes.position = [openMouth];
  mouth.updateMorphTargets();
  const tongue = oval(head,ridge,1.64,-.29,0,.214,.058,.35);
  const nose = rounded(head,skin,.97,.145,0,1.86,.70,1.635,.34);
  // Bend just the lower edge of the snout, making the grin visible head-on.
  const vertices = nose.geometry.attributes.position;
  const grin = vertices.clone();
  for (let i=0;i<vertices.count;i++) {
    const corner = (vertices.getZ(i)/.82)**2;
    const weight = Math.max(0,-vertices.getY(i)/.35);
    grin.setY(i,vertices.getY(i)+.17*corner*weight);
  }
  nose.geometry.morphAttributes.position = [grin];
  nose.updateMorphTargets();
  plate(head,.07,1.12,.31,.12);
  plate(head,-.48,1.045,.355,.43);
  plate(head,-.87,.696,.336,.99);
  plate(head,-.99,.186,.315,1.4);
  plate(head,-.865,-.265,.268,1.83);
  const eyes = [], fangs = [];
  for (const side of [-1,1]) {
    const eye = new THREE.Group();
    eye.position.set(.325,.515,side*.873);
    head.add(eye);
    const brow = oval(head,dark,.43,.81,side*.76,.19,.047,.046);
    eyes.push({eye,brow,side});
    oval(eye,dark,0,0,0,.153,.216,.089);
    oval(eye,tooth,.044,.081,side*.073,.051,.057,.026);
    oval(eye,tooth,-.042,-.064,side*.081,.022,.022,.012);
    oval(head,dark,1.738,.368,side*.598,.065,.063,.059);
    [1.02,1.46].forEach(x=>{
      const fang = part(head,new THREE.ConeGeometry(.083,.16,28),tooth,x,-.153,side*.767);
      fang.rotation.x=Math.PI;
      fangs.push(fang);
    });
    for(const [x,y,r] of [[-.27,.145,.067],[-.08,.08,.045],[-.215,-.02,.045]]) {
      oval(head,freckle,x,y,side*.89,r,r,.029);
    }
  }
  return {
    render(t,air,{look,smile,surprise,anger,working}){
      const blink = Math.max(0,1-Math.abs(t%4.7-3.2)*10);
      const face = look*(1-working);
      // Trace the rounded cheek as the head turns, so the eyes remain on the skin.
      for(const {eye,brow,side} of eyes) {
        const x = .325 + .275*face;
        const y = .515 + .177*face;
        const z = .14 + Math.sqrt(.77**2-(x-.19)**2-(y-.355)**2);
        eye.position.set(x,y,side*z);
        eye.rotation.y=side*face*.88;
        eye.scale.set(1+.21*surprise,(1-.94*blink)*(1+.22*surprise-.26*smile-.35*anger),1);
        brow.visible=anger>.01 || surprise>.01;
        brow.position.set(x-.012,y+.14+.139*surprise,side*(z-.054-.12*surprise));
        brow.rotation.set(0,side*face*.85,-.53*anger+.22*surprise);
        brow.scale.x=.21*(anger+surprise);
      }
      const open = .24*smile+.42*surprise+.04*air;
      jaw.rotation.z=-open*.37;
      jaw.position.y=-.32-open*.79;
      mouth.scale.y=1+open*4.9;
      mouth.position.y=-.137-open*.44;
      mouth.scale.z=1-.09*surprise;
      mouth.morphTargetInfluences[0]=smile+.85*surprise;
      tongue.position.y=-.173-open*.8;
      tongue.visible=smile+surprise>.12;
      nose.morphTargetInfluences[0]=smile;
      fangs.forEach(fang=>{fang.position.y=-.153+.118*smile;});
      head.rotation.z=.025*Math.sin(t*2.2)+air*.07+.072*surprise-.115*anger-.12*working;
      head.rotation.y=(.07*Math.sin(t*1.3)-.055)*(1-face)-.64*face+.044*anger*Math.sin(t*21);
      head.rotation.x=.085*smile*Math.sin(t*4);
      body.rotation.y=-.435*face;
      body.scale.y=1+.009*Math.sin(t*3)+.028*air-.044*anger;
      body.rotation.z=air*.08;
      renderer.render(scene,camera);
    },
    dispose(){
      const geometries = new Set(), materials = new Set();
      scene.traverse(obj=>{ if(obj.isMesh){ geometries.add(obj.geometry);materials.add(obj.material); } });
      geometries.forEach(g=>g.dispose());
      materials.forEach(m=>m.dispose());
      renderer.dispose();
    }
  };
}
