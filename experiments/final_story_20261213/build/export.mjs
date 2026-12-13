await fs.mkdir(OUT,{recursive:true});
await fs.writeFile(path.join(BUILD,'slide_manifest.json'),JSON.stringify({mainCount:MAIN_COUNT,slides,tableOwners,chartOwners},null,2));
const ppt=await PresentationFile.exportPptx(P);await ppt.save(path.join(BUILD,'candidate.pptx'));
await fs.mkdir(path.join(BUILD,'renders'),{recursive:true});
for(let i=0;i<P.slides.items.length;i++){
 const slide=P.slides.items[i];const png=await P.export({slide,format:'png',scale:1});await fs.writeFile(path.join(BUILD,'renders',`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
 const layout=await slide.export({format:'layout'});await fs.writeFile(path.join(BUILD,'renders',`slide-${String(i+1).padStart(2,'0')}.json`),await layout.text());
 console.log('rendered',i+1);
}
console.log(JSON.stringify({main:MAIN_COUNT,total:slides.length,charts:chartOwners.length,tables:tableOwners.length}));
