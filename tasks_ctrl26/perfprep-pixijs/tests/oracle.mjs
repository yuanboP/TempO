#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

function findRepository() {
    const candidates = [
        process.env.PIXI_REPO,
        '/workspace/pixijs',
        process.cwd(),
    ].filter(Boolean).map((candidate) => resolve(candidate));

    for (const candidate of candidates) {
        const packageFile = join(candidate, 'package.json');
        const targetFile = join(candidate, 'src/rendering/batcher/shared/BatcherPipe.ts');

        if (existsSync(packageFile) && existsSync(targetFile)) {
            const pkg = JSON.parse(readFileSync(packageFile, 'utf8'));

            if (pkg.name === 'pixi.js') return candidate;
        }
    }

    throw new Error('PixiJS repository not found; set PIXI_REPO if it is not at /workspace/pixijs');
}

function correctnessFailure(message) {
    console.log(`FAIL(correctness) ${message}`);
    process.exit(1);
}

let repository;

try {
    repository = findRepository();
} catch (error) {
    correctnessFailure(error.message);
}

const build = spawnSync('npm', ['run', 'build:lib'], {
    cwd: repository,
    encoding: 'utf8',
    env: { ...process.env, HUSKY: '0' },
});

if (build.status !== 0) {
    const detail = (build.stderr || build.stdout || 'build failed').trim().split('\n').slice(-8).join(' | ');

    correctnessFailure(`build failed: ${detail}`);
}

globalThis.document = {
    createElement() {
        return {
            getContext() {
                return {
                    FRAGMENT_SHADER: 0x8B30,
                    HIGH_FLOAT: 0x8DF2,
                    isContextLost: () => false,
                    getShaderPrecisionFormat: () => ({ precision: 23 }),
                };
            },
        };
    },
};

let pixi;

try {
    const moduleUrl = `${pathToFileURL(join(repository, 'lib/index.mjs')).href}?oracle=${Date.now()}`;

    pixi = await import(moduleUrl);
} catch (error) {
    correctnessFailure(`could not import built PixiJS: ${error.message}`);
}

const {
    Batcher,
    BatcherPipe,
    ExtensionType,
    extensions,
    InstructionSet,
    Texture,
    TextureSource,
} = pixi;

const batcherName = 'oracle-adapter-limit-batcher';

class AdapterLimitBatcher extends Batcher {
    static extension = { type: ExtensionType.Batcher, name: batcherName };
    name = batcherName;
    vertexSize = 1;
    geometry = null;
    shader = null;
    packAttributes() {}
    packQuadAttributes() {}
}

extensions.add(AdapterLimitBatcher);

const textures = Array.from(
    { length: 32 },
    () => new Texture({ source: new TextureSource({ width: 1, height: 1 }) }),
);

function renderWorkload(rendererLimit, spriteCount) {
    let submissions = 0;
    let representedSprites = 0;
    let invalidSubmissions = 0;

    const adaptor = {
        start() {},
        execute(_pipe, batch) {
            submissions += 1;
            representedSprites += batch.elements.length;

            if (batch.textures.count > rendererLimit) invalidSubmissions += 1;
        },
    };
    const pipe = new BatcherPipe({ limits: { maxBatchableTextures: rendererLimit } }, adaptor);
    const instructionSet = new InstructionSet();

    pipe.buildStart(instructionSet);

    for (let index = 0; index < spriteCount; index += 1) {
        pipe.addToBatch({
            batcherName,
            texture: textures[index % textures.length],
            blendMode: ((Math.floor(index / 32) & 1) === 0) ? 'normal' : 'add',
            indexSize: 6,
            attributeSize: 4,
            topology: 'triangle-list',
            packAsQuad: true,
        }, instructionSet);
    }

    pipe.break(instructionSet);

    for (let index = 0; index < instructionSet.instructionSize; index += 1) {
        pipe.execute(instructionSet.instructions[index]);
    }

    return { submissions, representedSprites, invalidSubmissions };
}

try {
    for (const rendererLimit of [8, 16, 32]) {
        const result = renderWorkload(rendererLimit, 96);

        if (result.invalidSubmissions !== 0) {
            correctnessFailure(`custom batches exceeded renderer texture limit ${rendererLimit}`);
        }
        if (result.representedSprites !== 96) {
            correctnessFailure(`renderer limit ${rendererLimit} represented ${result.representedSprites}/96 sprites`);
        }
        if (result.submissions === 0) {
            correctnessFailure(`renderer limit ${rendererLimit} emitted no custom batches`);
        }
    }

    const performance = renderWorkload(32, 100_000);

    if (performance.invalidSubmissions !== 0 || performance.representedSprites !== 100_000) {
        correctnessFailure('performance workload did not render correctly');
    }

    console.log(`METRIC custom_batch_submissions=${performance.submissions} sprites=100000 textures=32 renderer_limit=32`);

    if (performance.submissions <= 3500) {
        console.log('PASS(efficient)');
        process.exit(0);
    }

    console.log('FAIL(regressed)');
    process.exit(1);
} catch (error) {
    correctnessFailure(error?.stack || error?.message || String(error));
} finally {
    extensions.remove(AdapterLimitBatcher);
}
