import test from "node:test";
import assert from "node:assert/strict";
import {poseAt, resultMood} from "../src/components/reactions.js";
import {parseInitialData} from "../src/initialData.js";

const normal = {num_fragments:8,total_bytes:624,results:[{order:[1,0],accuracy:1,total_overlap:112,nodes_explored:40320}]};

test("ordinary runs smile and large runs surprise the mascot",()=>{
  assert.equal(resultMood(normal),"happy");
  for(const changes of [
    {num_fragments:32}, {total_bytes:1048576},
    {results:[{order:[0,1],nodes_explored:1000000}]},
    {results:[{order:[1,0],total_overlap:1024}]}
  ]) assert.equal(resultMood({...normal,...changes}),"amazed");
});

test("skipped rows cannot trigger a large-run celebration",()=>{
  const skipped = {order:[],skipped:true,accuracy:1,nodes_explored:1e7};
  assert.equal(resultMood({...normal,results:[skipped]}),"angry");
  assert.equal(resultMood({...normal,results:[skipped,{order:[1,0],accuracy:0}]}),"angry");
  assert.equal(resultMood({...normal,results:[skipped,...normal.results]}),"happy");
});

test("animations turn toward the viewer, hop, then return to idle",()=>{
  for(const [kind,expression] of [["amazed","surprise"],["happy","smile"],["angry","anger"]]){
    const pose = poseAt(1,kind,1.4,false);
    assert.equal(pose[expression],1);
    assert.equal(pose.look,1);
    assert.ok(pose.bounce>0);
    assert.equal(poseAt(0,kind,1.4,true).bounce,0);
    assert.equal(poseAt(8,kind,8,false)[expression],0);
  }
});

test("startup accepts skipped measurements from older servers without changing names",()=>{
  assert.deepEqual(parseInitialData('{"name":"NaN.txt","time_sec":NaN}'),{name:"NaN.txt",time_sec:null});
});
