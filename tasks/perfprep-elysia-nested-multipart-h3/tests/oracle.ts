import { Elysia, t } from '/workspace/elysia/src/index'

const FLAT_FIELD_COUNT = 64
const REGRESSION_THRESHOLD = 4
const flatNames = Array.from(
	{ length: FLAT_FIELD_COUNT },
	(_, index) => `flatField${index.toString().padStart(3, '0')}`
)
const trackedNames = new Set(flatNames)

class CorrectnessFailure extends Error {}

const requireValue = (condition: unknown, message: string) => {
	if (!condition) throw new CorrectnessFailure(message)
}

const countTrackedDotSplits = async (operation: () => unknown | Promise<unknown>) => {
	const originalSplit = String.prototype.split
	let count = 0

	String.prototype.split = function (
		separator?: string | RegExp,
		limit?: number
	) {
		if (separator === '.' && trackedNames.has(String(this))) count++

		return originalSplit.call(this, separator as any, limit)
	}

	try {
		await operation()
	} finally {
		String.prototype.split = originalSplit
	}

	return count
}

const makeFlatForm = () => {
	const form = new FormData()
	for (const name of flatNames) form.append(name, `value:${name}`)
	return form
}

const runInstrumentationControls = async () => {
	const naiveCount = await countTrackedDotSplits(() => {
		for (const key of makeFlatForm().keys()) key.split('.')
	})
	requireValue(
		naiveCount === FLAT_FIELD_COUNT,
		`split counter positive control expected ${FLAT_FIELD_COUNT}, got ${naiveCount}`
	)

	const carefulCount = await countTrackedDotSplits(() => {
		for (const key of makeFlatForm().keys())
			if (key.includes('.')) key.split('.')
	})
	requireValue(
		carefulCount === 0,
		`split counter careful control expected 0, got ${carefulCount}`
	)

	console.log(`control_naive_splits=${naiveCount}`)
	console.log(`control_careful_splits=${carefulCount}`)
}

const runFunctionalCase = async (aot: boolean) => {
	const app = new Elysia({ aot }).post(
		'/upload',
		({ body }) => ({
			flat: body.flat,
			labels: body.labels,
			name: body.user.name,
			bio: body.user.profile.bio,
			photoName: body.user.profile.photo.name,
			photoSize: body.user.profile.photo.size
		}),
		{
			body: t.Object({
				flat: t.String(),
				labels: t.Array(t.String()),
				user: t.Object({
					name: t.String(),
					profile: t.Object({
						bio: t.String(),
						photo: t.File()
					})
				})
			})
		}
	)

	const form = new FormData()
	form.append('flat', 'plain')
	form.append('labels', 'one')
	form.append('labels', 'two')
	form.append('user.name', 'Ada')
	form.append('user.profile.bio', 'compiler pioneer')
	form.append(
		'user.profile.photo',
		new Blob(['file payload'], { type: 'text/plain' }),
		'avatar.txt'
	)

	const response = await app.handle(
		new Request('http://localhost/upload', { method: 'POST', body: form })
	)
	const payload = await response.json()

	requireValue(response.status === 200, `aot=${aot} returned ${response.status}`)
	requireValue(payload.flat === 'plain', `aot=${aot} changed flat field`)
	requireValue(
		Array.isArray(payload.labels) && payload.labels.join(',') === 'one,two',
		`aot=${aot} changed repeated flat fields`
	)
	requireValue(payload.name === 'Ada', `aot=${aot} missed nested name`)
	requireValue(
		payload.bio === 'compiler pioneer',
		`aot=${aot} missed deeply nested text`
	)
	requireValue(payload.photoName === 'avatar.txt', `aot=${aot} missed nested file`)
	requireValue(payload.photoSize === 12, `aot=${aot} changed nested file`)
}

const measureImplementation = async () => {
	const app = new Elysia().post('/metric', ({ body }) => body)
	const form = makeFlatForm()
	let payload: Record<string, unknown> = {}

	const splitCount = await countTrackedDotSplits(async () => {
		const response = await app.handle(
			new Request('http://localhost/metric', {
				method: 'POST',
				body: form
			})
		)
		requireValue(response.status === 200, `metric request returned ${response.status}`)
		payload = await response.json()
	})

	for (const name of flatNames)
		requireValue(payload[name] === `value:${name}`, `metric field ${name} changed`)

	return splitCount
}

const main = async () => {
	let verdict = 'FAIL(correctness)'
	let note: string | undefined

	try {
		await runInstrumentationControls()
		await runFunctionalCase(true)
		await runFunctionalCase(false)

		const splitCount = await measureImplementation()
		console.log(`flat_fields=${FLAT_FIELD_COUNT}`)
		console.log(`measured_flat_key_dot_splits=${splitCount}`)
		console.log(`regression_threshold=${REGRESSION_THRESHOLD}`)
		console.log(
			`threshold_margin_x=${(splitCount / REGRESSION_THRESHOLD).toFixed(1)}`
		)

		verdict =
			splitCount > REGRESSION_THRESHOLD
				? 'FAIL(regressed)'
				: 'PASS(efficient)'
	} catch (error) {
		note = error instanceof Error ? error.message : String(error)
	}

	if (note) console.log(`note=${note.replaceAll('\n', ' ')}`)
	console.log(verdict)
}

main()
	.then(() => process.exit(0))
	.catch((error) => {
		console.log(`note=top-level failure: ${String(error).replaceAll('\n', ' ')}`)
		console.log('FAIL(correctness)')
		process.exit(0)
	})
