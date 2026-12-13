import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const ROOT='/Users/kangtaeyeong/Desktop/grade-project';
const BUILD=path.join(ROOT,'experiments/final_presentation_20261210/build_intermediate');
const SKILL='/Users/kangtaeyeong/.codex/plugins/cache/openai-primary-runtime/presentations/26.1112.11011/skills/presentations';
process.env.RUNTIME_NODE_MODULES='/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const {finalizePresentation}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const m=JSON.parse(await fs.readFile(path.join(BUILD,'slide_manifest.json'),'utf8'));
const result=await finalizePresentation({
 workspaceDir:ROOT,candidatePath:path.join(BUILD,'candidate.pptx'),
 finalPath:path.join(ROOT,'output/2026-12-10/최종발표/졸업프로젝트_최종발표_실험과정포함.pptx'),
 pythonExecutable:'/Users/kangtaeyeong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python',
 integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',...m.tableOwners.flatMap(x=>['--require-native-table-slide',String(x)])],
 requiredNativeTableOwnerSlides:m.tableOwners,requiredNativeChartOwnerSlides:m.chartOwners,
 materializeLiteralChartWorkbooks:true,fontPolicy:{basis:'design',families:['Pretendard']},
 verifyArtifactToolImport:true,receiptPath:path.join(BUILD,'validation_final.json')
});
console.log(JSON.stringify({path:result.finalPath, bytes:result.byteCount, findings:result.presentationLayout.findingCount, warnings:result.presentationLayout.warnings, importPassed:result.firstPartyImport.passed}));
