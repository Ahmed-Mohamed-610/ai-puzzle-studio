import test from 'node:test';
import assert from 'node:assert/strict';
import {GOAL,ORIGINAL,SUDOKU_PRESETS,validatePuzzle,inversions,isSolvable,neighbors,manhattan,solvePuzzle,scramble,parseSudoku,validateSudoku,solveSudoku} from '../demo/algorithms.mjs';
const assertPath=r=>{
  assert.equal(r.status,'solved');assert.deepEqual(r.path.at(-1),GOAL);
  for(let i=1;i<r.path.length;i++)assert.ok(neighbors(r.path[i-1]).some(n=>n.join('')===r.path[i].join('')));
  assert.equal(r.moves,r.path.length-1);
};
test('rejects invalid tile count, duplicates, noninteger and invalid method',()=>{
  for(const b of [[0],Array(9).fill(1),[0,1,2,3,4,5,6,7,8.5]])assert.throws(()=>validatePuzzle(b));
  assert.throws(()=>solvePuzzle(ORIGINAL,'unknown'));
});
test('parity rejects impossible states before expansion',()=>{
  const bad=[0,2,1,3,4,5,6,7,8];assert.equal(inversions(bad),1);assert.equal(isSolvable(bad),false);
  for(const m of ['bfs','dfs','astar']){const r=solvePuzzle(bad,m);assert.equal(r.status,'unsolvable');assert.equal(r.expanded,0);}
});
test('solved goal costs zero; heuristic ignores blank',()=>{assert.equal(manhattan(GOAL),0);for(const m of ['bfs','dfs','astar'])assert.equal(solvePuzzle(GOAL,m).moves,0);});
test('legal neighbors and original 3-move optimal path',()=>{assert.equal(neighbors(GOAL).length,2);for(const m of ['bfs','astar']){const r=solvePuzzle(ORIGINAL,m);assertPath(r);assert.equal(r.moves,3);}});
test('A* and BFS agree on several reproducible random-walk states',()=>{
  let s=123456789;const rng=()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/2**32;};
  for(let n of [8,12,17,21]){const b=scramble(n,rng);assert.ok(isSolvable(b));const x=solvePuzzle(b,'bfs'),y=solvePuzzle(b,'astar');assertPath(x);assertPath(y);assert.equal(x.moves,y.moves);assert.ok(y.expanded<=x.expanded);}
});
test('DFS explicitly bounds depth and expansions',()=>{
  assert.equal(solvePuzzle(ORIGINAL,'dfs',{depthLimit:1}).status,'limit');
  assert.equal(solvePuzzle(ORIGINAL,'bfs',{maxExpanded:1}).status,'limit');
  const r=solvePuzzle(ORIGINAL,'dfs');assertPath(r);assert.ok(r.moves<=18);
});
test('all Sudoku presets are solved and preserve givens',()=>{
  for(const str of Object.values(SUDOKU_PRESETS)){const b=parseSudoku(str);const copy=b.slice();const r=solveSudoku(b);assert.equal(r.status,'solved');assert.ok(r.solution.every(x=>x>0));validateSudoku(r.solution);b.forEach((v,i)=>{if(v)assert.equal(r.solution[i],v);});assert.deepEqual(b,copy);}
});
test('Sudoku input validates size, digits and duplicate givens',()=>{
  assert.throws(()=>parseSudoku('123'));assert.throws(()=>validateSudoku(Array(81).fill(1)));
  assert.throws(()=>validateSudoku([...Array(80).fill(0),10]));
});
test('Sudoku detects valid-looking contradictory puzzle',()=>{
  const b=Array(81).fill(0);[1,2,3,4,5,6,7,8].forEach((v,i)=>b[i]=v);b[17]=9;validateSudoku(b);
  assert.equal(solveSudoku(b).status,'unsolvable');
});
test('empty Sudoku finds a valid solution, trace capped, bounded run is explicit',()=>{
  const b=Array(81).fill(0);const r=solveSudoku(b,{traceLimit:2});assert.equal(r.status,'solved');validateSudoku(r.solution);assert.ok(r.solution.every(v=>v>0));assert.equal(r.trace.length,2);assert.equal(r.traceTruncated,true);
  assert.equal(solveSudoku(b,{maxBranches:1}).status,'limit');
});
test('sparse arrays are rejected rather than producing partial state',()=>{
  const board=[0,1,2,3,4,5,6,7,8];delete board[8];
  assert.throws(()=>validatePuzzle(board));
  const sudoku=Array(81).fill(0);delete sudoku[50];assert.throws(()=>validateSudoku(sudoku));
});
test('optional Sudoku uniqueness distinguishes one and multiple solutions',()=>{
  const classic=solveSudoku(parseSudoku(SUDOKU_PRESETS.classic),{checkUniqueness:true});
  assert.equal(classic.uniqueness,'unique');assert.equal(classic.solutionsFound,1);
  const empty=solveSudoku(Array(81).fill(0),{checkUniqueness:true,traceLimit:3});
  assert.equal(empty.uniqueness,'multiple');assert.equal(empty.solutionsFound,2);validateSudoku(empty.solution);
  assert.equal(empty.branchTrace.length,3);assert.equal(empty.branchTraceTruncated,true);
});
test('uniqueness does not make a false claim after an explicit cap',()=>{
  const empty=Array(81).fill(0);
  const first=solveSudoku(empty);
  assert.equal(first.uniqueness,'not-checked');
  const bounded=solveSudoku(empty,{checkUniqueness:true,maxBranches:first.branches});
  assert.equal(bounded.status,'solved');assert.equal(bounded.uniqueness,'unknown');assert.equal(bounded.solutionsFound,1);
  assert.equal(solveSudoku(empty,{checkUniqueness:true,maxBranches:1}).uniqueness,'unknown');
  const impossible=Array(81).fill(0);[1,2,3,4,5,6,7,8].forEach((v,i)=>impossible[i]=v);impossible[17]=9;
  assert.equal(solveSudoku(impossible,{checkUniqueness:true}).uniqueness,'none');
  assert.throws(()=>solveSudoku(empty,{checkUniqueness:'true'}));
});
