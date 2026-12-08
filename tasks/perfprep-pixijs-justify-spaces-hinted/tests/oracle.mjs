#!/usr/bin/env node
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { existsSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const repoRoot = resolve(process.env.PIXIJS_REPO ?? process.cwd());
const oracleDepsRoot = resolve(process.env.PIXIJS_ORACLE_DEPS ?? repoRoot);
const requireFromOracleDeps = createRequire(join(oracleDepsRoot, 'package.json'));
const { createCanvas, Image, ImageData, DOMMatrix, Path2D, GlobalFonts } = requireFromOracleDeps('@napi-rs/canvas');

// The minimal Linux base image ships no system fonts, so skia (via @napi-rs/canvas)
// measures every glyph as width 0. Text layout - word wrap, justify distribution,
// hyphen/dash break points - is entirely driven by measured glyph widths, so with no
// font the verifier cannot exercise the feature at all (e.g. SplitText never wraps).
// When (and only when) no font is registered, alias a real TTF that ships with the
// checked-out repo to the family names the workloads use. On any host that already
// exposes fonts this is a no-op, so real environments are unaffected.
if (GlobalFonts && typeof GlobalFonts.registerFromPath === 'function' && GlobalFonts.families.length === 0)
{
    const fontCandidates = [
        'examples/assets/webfont-loader/Grandstander-ExtraBold.ttf',
        'tests/utils/assets/fonts/Herborn.ttf',
        'node_modules/three/examples/fonts/ttf/kenpixel.ttf',
    ];
    for (const relativePath of fontCandidates)
    {
        const fontPath = join(repoRoot, relativePath);
        if (existsSync(fontPath))
        {
            GlobalFonts.registerFromPath(fontPath, 'Arial');
            break;
        }
    }
}

function failCorrectness(message)
{
    console.log(`correctness_error=${String(message).replace(/\s+/g, ' ')}`);
    console.log('FAIL(correctness)');
    process.exit(1);
}

function assert(condition, message)
{
    if (!condition) throw new Error(message);
}

const build = spawnSync('npm', ['run', 'build:lib'], { cwd: repoRoot, stdio: 'inherit', env: process.env });
if (build.status !== 0) failCorrectness(`build exited ${build.status}`);

Object.assign(globalThis, { Image, ImageData, DOMMatrix, Path2D });

let pixi;
try
{
    pixi = await import(`${pathToFileURL(join(repoRoot, 'lib/index.mjs')).href}?oracle=${Date.now()}`);
}
catch (error)
{
    failCorrectness(`unable to import built PixiJS: ${error.stack || error}`);
}

const {
    BitmapFontManager,
    CanvasTextGenerator,
    DOMAdapter,
    SplitText,
    TextStyle,
} = pixi;

const contextConstructor = createCanvas(1, 1).getContext('2d').constructor;

DOMAdapter.set({
    createCanvas: (width = 0, height = 0) => createCanvas(width, height),
    createImage: () => new Image(),
    getCanvasRenderingContext2D: () => contextConstructor,
    getWebGLRenderingContext: () => class WebGLRenderingContext {},
    getNavigator: () => ({ userAgent: 'harbor-oracle', gpu: null }),
    getBaseUrl: () => 'file:///',
    getFontFaceSet: () => null,
    fetch: globalThis.fetch,
    parseXML: () => { throw new Error('XML parsing is not used by this verifier'); },
});

function contentLines(layout)
{
    return layout.lines.filter((line) => line.chars.length > 0).map((line) => line.chars.join(''));
}

function render(text, style)
{
    const result = CanvasTextGenerator.getCanvasAndContext({ text, style, resolution: 1 });
    const { canvas, context } = result.canvasAndContext;
    const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
    const hash = createHash('sha256').update(pixels).digest('hex');
    const frame = [result.frame.x, result.frame.y, result.frame.width, result.frame.height];

    CanvasTextGenerator.returnCanvasAndContext(result.canvasAndContext);

    return { frame, hash };
}

async function runCorrectness()
{
    const originalFillText = contextConstructor.prototype.fillText;
    const drawCalls = [];

    contextConstructor.prototype.fillText = function(text, x, y, ...rest)
    {
        drawCalls.push({ text: String(text), x, y, font: this.font, fillStyle: String(this.fillStyle) });
        return originalFillText.call(this, text, x, y, ...rest);
    };

    try
    {
        const style = new TextStyle({
            fontFamily: 'Arial', fontSize: 20, fill: '#ffffff', align: 'justify',
            wordWrap: true, wordWrapWidth: 170,
        });
        const output = CanvasTextGenerator.getCanvasAndContext({
            text: 'one two three four five six seven eight\nfinal line', style, resolution: 1,
        });
        CanvasTextGenerator.returnCanvasAndContext(output.canvasAndContext);
    }
    finally
    {
        contextConstructor.prototype.fillText = originalFillText;
    }

    const callsByY = new Map();
    for (const call of drawCalls)
    {
        const key = call.y.toFixed(3);
        if (!callsByY.has(key)) callsByY.set(key, []);
        callsByY.get(key).push(call);
    }
    const drawnLines = [...callsByY.values()];

    assert(drawnLines.length >= 2, 'Canvas Text justification did not wrap to multiple lines');
    assert(drawnLines.slice(0, -1).some((line) => line.length > 1), 'Canvas Text did not distribute justified words');
    assert(drawnLines.at(-1).length === 1 && drawnLines.at(-1)[0].text.includes(' '), 'Canvas Text stretched the final line');

    const taggedStyle = new TextStyle({
        fontFamily: 'Arial', fontSize: 20, fill: '#ffffff', align: 'justify',
        wordWrap: true, wordWrapWidth: 260,
        stroke: { color: '#111111', width: 1 },
        dropShadow: { color: '#000000', alpha: 0.7, blur: 4, distance: 3, angle: Math.PI / 4 },
        tagStyles: {
            red: { fill: '#ff4040', fontWeight: 'bold' },
            green: { fill: '#40ff40', fontStyle: 'italic', dropShadow: false },
            blue: { fill: '#4080ff', fontVariant: 'small-caps' },
        },
    });
    const taggedCalls = [];
    contextConstructor.prototype.fillText = function(text, x, y, ...rest)
    {
        taggedCalls.push({ text: String(text), font: this.font, fillStyle: String(this.fillStyle) });
        return originalFillText.call(this, text, x, y, ...rest);
    };
    let tagged;
    try
    {
        tagged = render(
            '<red>alpha beta gamma delta</red> <green>epsilon zeta eta theta</green> '
            + '<blue>iota kappa lambda mu</blue>\nfinal line untouched',
            taggedStyle,
        );
    }
    finally
    {
        contextConstructor.prototype.fillText = originalFillText;
    }

    assert(tagged.frame[2] > 0 && tagged.frame[3] > 0, 'tagged Canvas Text produced an empty frame');
    assert(taggedCalls.some((call) => /bold|700/.test(call.font)), 'tagged bold style was not rendered');
    assert(taggedCalls.some((call) => /italic/.test(call.font)), 'tagged italic style was not rendered');
    assert(taggedCalls.some((call) => /small-caps/.test(call.font)), 'tagged font variant was not rendered');
    assert(new Set(taggedCalls.map((call) => call.fillStyle)).size >= 3, 'mixed tagged fills were not preserved');

    const splitOptions = {
        text: 'one two three four five six seven eight nine ten',
        style: { fontFamily: 'Arial', fontSize: 20, fill: '#ffffff', wordWrap: true, wordWrapWidth: 170 },
    };
    const leftSplit = new SplitText({ ...splitOptions, style: { ...splitOptions.style, align: 'left' } });
    const justifySplit = new SplitText({ ...splitOptions, style: { ...splitOptions.style, align: 'justify' } });

    assert(justifySplit.lines.length >= 2, 'SplitText did not wrap to multiple lines');
    const leftFirstWords = leftSplit.lines[0].children;
    const justifiedFirstWords = justifySplit.lines[0].children;
    assert(justifiedFirstWords.length > 1, 'SplitText first line has no word gaps to justify');
    assert(
        justifiedFirstWords.at(-1).x > leftFirstWords.at(-1).x + 1,
        'SplitText did not expand non-final line word gaps',
    );
    const leftLastWords = leftSplit.lines.at(-1).children;
    const justifiedLastWords = justifySplit.lines.at(-1).children;
    assert(
        Math.abs(justifiedLastWords.at(-1).x - leftLastWords.at(-1).x) < 0.01,
        'SplitText expanded the final line',
    );
    leftSplit.destroy({ children: true });
    justifySplit.destroy({ children: true });

    const baseBitmap = { fontFamily: 'Arial', fontSize: 20, fill: '#ffffff', wordWrapWidth: 1000 };
    const modes = [
        ['normal', new TextStyle({ ...baseBitmap, whiteSpace: 'normal', wordWrap: true }), ['A B C']],
        ['pre', new TextStyle({ ...baseBitmap, whiteSpace: 'pre', wordWrap: false }), ['A   B', 'C']],
        ['nowrap', new TextStyle({ ...baseBitmap, whiteSpace: 'normal', wordWrap: false }), ['A B C']],
        ['pre-line', new TextStyle({ ...baseBitmap, whiteSpace: 'pre-line', wordWrap: true }), ['A B', 'C']],
        ['pre-wrap', new TextStyle({ ...baseBitmap, whiteSpace: 'pre', wordWrap: true }), ['A   B', 'C']],
    ];

    for (const [name, modeStyle, expected] of modes)
    {
        const actual = contentLines(BitmapFontManager.getLayout('A   B\nC', modeStyle, false));
        assert(JSON.stringify(actual) === JSON.stringify(expected), `bitmap whiteSpace ${name} mismatch: ${JSON.stringify(actual)}`);
    }

    for (const punctuation of ['-', '\u2013', '\u2014', '\u00ad'])
    {
        const noWrapStyle = new TextStyle({ ...baseBitmap, wordWrap: false });
        const probe = BitmapFontManager.getLayout(`alpha${punctuation}`, noWrapStyle);
        const wrapWidth = probe.width * probe.scale + 1;
        const wrapStyle = new TextStyle({ ...baseBitmap, wordWrap: true, wordWrapWidth: wrapWidth });
        const lines = contentLines(BitmapFontManager.getLayout(`alpha${punctuation}beta`, wrapStyle));

        assert(lines.length >= 2, `bitmap text did not wrap after ${JSON.stringify(punctuation)}`);
        assert(lines[0].endsWith(punctuation), `break character ${JSON.stringify(punctuation)} did not stay on preceding line`);
        assert(lines[1].startsWith('b'), `text after ${JSON.stringify(punctuation)} did not move to next line`);
    }

    const styleNormal = new TextStyle({ ...baseBitmap, fontStyle: 'normal', fontVariant: 'normal', fontWeight: 'normal' });
    const styleBold = new TextStyle({ ...baseBitmap, fontStyle: 'normal', fontVariant: 'normal', fontWeight: 'bold' });
    const styleItalic = new TextStyle({ ...baseBitmap, fontStyle: 'italic', fontVariant: 'normal', fontWeight: 'normal' });
    const styleVariant = new TextStyle({ ...baseBitmap, fontStyle: 'normal', fontVariant: 'small-caps', fontWeight: 'normal' });
    const fonts = [styleNormal, styleBold, styleItalic, styleVariant].map((style) => BitmapFontManager.getFont('AVf', style));

    assert(new Set(fonts).size === fonts.length, 'font style, variant, and weight combinations shared a dynamic bitmap font');

    const size20 = new TextStyle({ ...baseBitmap, fontSize: 20 });
    const size40 = new TextStyle({ ...baseBitmap, fontSize: 40 });
    const layout20 = BitmapFontManager.getLayout('AVAVA', size20);
    const layout40 = BitmapFontManager.getLayout('AVAVA', size40);
    const renderedWidth20 = layout20.width * layout20.scale;
    const renderedWidth40 = layout40.width * layout40.scale;

    assert(renderedWidth40 / renderedWidth20 > 1.95 && renderedWidth40 / renderedWidth20 < 2.05, 'dynamic bitmap font sizing is not proportional');
    const normalFont = fonts[0];
    assert(Number.isFinite(normalFont.chars.f.xAdvance) && normalFont.chars.f.xAdvance > 0, 'glyph advance is invalid');
    assert(Number.isFinite(normalFont.chars.A.kerning.V ?? 0), 'kerning data is invalid');

    const decorated = BitmapFontManager.install({
        name: `oracle-decorated-${process.pid}`,
        style: {
            fontFamily: 'Arial', fontSize: 24, fill: '#ffffff',
            stroke: { color: '#222222', width: 3 },
            dropShadow: { color: '#000000', alpha: 0.8, blur: 3, distance: 4, angle: Math.PI / 4 },
        },
        chars: 'AfV ', padding: 7, skipKerning: false,
    });
    const decoratedGlyph = decorated.chars.A;
    assert(decoratedGlyph.xOffset < 0 && decoratedGlyph.yOffset < 0, 'bitmap glyph padding offsets were not applied');
    assert(decoratedGlyph.texture.frame.width > decoratedGlyph.xAdvance, 'stroke/drop-shadow padding did not expand glyph frame');
    BitmapFontManager.uninstall(`oracle-decorated-${process.pid}`);

    return { taggedFrame: tagged.frame.join('x'), taggedHash: tagged.hash };
}

function makeWorkloadPage(pageIndex)
{
    const words = [];
    for (let i = 0; i < 12; i++) words.push(`p${pageIndex}w${i}`);
    const runText = words.join(' ');
    const pattern = ['a', 'b', 'c', 'b', 'a', 'b', 'c', 'b'];
    const paragraphs = [];

    for (let paragraph = 0; paragraph < 16; paragraph++)
    {
        paragraphs.push(pattern.map((tag, run) => {
            const suffix = run === pattern.length - 1 ? '' : ' ';
            return `<${tag}>${runText}${suffix}</${tag}>`;
        }).join(''));
    }

    return paragraphs.join('\n');
}

function runEfficiency()
{
    const style = new TextStyle({
        fontFamily: 'Arial', fontSize: 20, align: 'justify', wordWrap: true, wordWrapWidth: 720,
        fill: '#ffffff', stroke: { color: '#111111', width: 1 },
        dropShadow: { color: '#000000', alpha: 0.7, blur: 4, distance: 3, angle: Math.PI / 4 },
        tagStyles: {
            a: { fill: '#ff7070', fontWeight: 'bold' },
            b: { fill: '#70ff70', fontStyle: 'italic', dropShadow: false },
            c: { fill: '#7080ff', fontWeight: '600', fontStyle: 'oblique' },
        },
    });
    const pages = Array.from({ length: 32 }, (_, index) => makeWorkloadPage(index));
    const originalSplit = String.prototype.split;
    let asciiSpaceSplitCalls = 0;

    String.prototype.split = function(separator, ...args)
    {
        if (separator === ' ') asciiSpaceSplitCalls++;
        return originalSplit.call(this, separator, ...args);
    };

    try
    {
        for (const text of pages)
        {
            const output = CanvasTextGenerator.getCanvasAndContext({ text, style, resolution: 1 });
            CanvasTextGenerator.returnCanvasAndContext(output.canvasAndContext);
        }
    }
    finally
    {
        String.prototype.split = originalSplit;
    }

    return asciiSpaceSplitCalls;
}

let correctness;
try
{
    correctness = await runCorrectness();
}
catch (error)
{
    failCorrectness(error.stack || error);
}

console.log(`correctness_tagged_frame=${correctness.taggedFrame}`);
console.log(`correctness_tagged_pixel_sha256=${correctness.taggedHash}`);
console.log('PASS(correctness)');

let metric;
try
{
    metric = runEfficiency();
}
catch (error)
{
    failCorrectness(`performance workload could not execute: ${error.stack || error}`);
}

const efficientLimit = 55000;
console.log(`metric_ascii_space_split_calls=${metric}`);
console.log(`metric_limit=${efficientLimit}`);
if (metric <= efficientLimit)
{
    console.log('PASS(efficient)');
    process.exit(0);
}
console.log('FAIL(regressed)');
process.exit(1);
