package perfprep;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.Reader;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

import com.fasterxml.jackson.annotation.JsonFormat;
import com.fasterxml.jackson.core.Base64Variant;
import com.fasterxml.jackson.core.Base64Variants;
import com.fasterxml.jackson.core.JsonGenerator;
import com.fasterxml.jackson.core.SerializableString;
import com.fasterxml.jackson.core.util.JsonGeneratorDelegate;
import com.fasterxml.jackson.databind.JsonMappingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.json.JsonMapper;

public class PackedVectorOracleTest {
    private static final int VECTOR_LENGTH = 4096;
    private static final int VECTOR_COUNT = 24;
    private static final int MIN_FULL_VECTOR_TEXT = 16000;

    static class BinaryFloatBean {
        @JsonFormat(shape = JsonFormat.Shape.BINARY)
        public float[] vector;
        public BinaryFloatBean() { }
        BinaryFloatBean(float[] vector) { this.vector = vector; }
    }

    static class BinaryDoubleBean {
        @JsonFormat(shape = JsonFormat.Shape.BINARY)
        public double[] vector;
        public BinaryDoubleBean() { }
        BinaryDoubleBean(double[] vector) { this.vector = vector; }
    }

    static class NaturalBean {
        @JsonFormat(shape = JsonFormat.Shape.NATURAL)
        public float[] floats;
        @JsonFormat(shape = JsonFormat.Shape.ARRAY)
        public double[] doubles;
        public NaturalBean() { }
        NaturalBean(float[] floats, double[] doubles) {
            this.floats = floats;
            this.doubles = doubles;
        }
    }

    static class PairBean {
        @JsonFormat(shape = JsonFormat.Shape.BINARY)
        public float[] floats;
        @JsonFormat(shape = JsonFormat.Shape.BINARY)
        public double[] doubles;
        public PairBean() { }
        PairBean(float[] floats, double[] doubles) {
            this.floats = floats;
            this.doubles = doubles;
        }
    }

    static class CountingGenerator extends JsonGeneratorDelegate {
        int fullVectorTemporaryWrites;
        int binaryWrites;

        CountingGenerator(JsonGenerator delegate) {
            super(delegate, true);
        }

        private void observeLength(int length) {
            if (length >= MIN_FULL_VECTOR_TEXT) {
                fullVectorTemporaryWrites++;
            }
        }

        @Override
        public void writeString(String text) throws IOException {
            if (text != null) observeLength(text.length());
            super.writeString(text);
        }

        @Override
        public void writeString(char[] text, int offset, int length) throws IOException {
            observeLength(length);
            super.writeString(text, offset, length);
        }

        @Override
        public void writeString(Reader reader, int length) throws IOException {
            observeLength(length);
            super.writeString(reader, length);
        }

        @Override
        public void writeString(SerializableString text) throws IOException {
            if (text != null) observeLength(text.getValue().length());
            super.writeString(text);
        }

        @Override
        public void writeUTF8String(byte[] text, int offset, int length) throws IOException {
            observeLength(length);
            super.writeUTF8String(text, offset, length);
        }

        @Override
        public void writeRawUTF8String(byte[] text, int offset, int length) throws IOException {
            observeLength(length);
            super.writeRawUTF8String(text, offset, length);
        }

        @Override
        public void writeRaw(String text) throws IOException {
            if (text != null) observeLength(text.length());
            super.writeRaw(text);
        }

        @Override
        public void writeRaw(String text, int offset, int length) throws IOException {
            observeLength(length);
            super.writeRaw(text, offset, length);
        }

        @Override
        public void writeRaw(char[] text, int offset, int length) throws IOException {
            observeLength(length);
            super.writeRaw(text, offset, length);
        }

        @Override
        public void writeRawValue(String text) throws IOException {
            if (text != null) observeLength(text.length());
            super.writeRawValue(text);
        }

        @Override
        public void writeRawValue(String text, int offset, int length) throws IOException {
            observeLength(length);
            super.writeRawValue(text, offset, length);
        }

        @Override
        public void writeRawValue(char[] text, int offset, int length) throws IOException {
            observeLength(length);
            super.writeRawValue(text, offset, length);
        }

        @Override
        public void writeBinary(Base64Variant variant, byte[] data, int offset, int length)
                throws IOException {
            binaryWrites++;
            super.writeBinary(variant, data, offset, length);
        }
    }

    public static void main(String[] args) throws Exception {
        new PackedVectorOracleTest().verifyPackedVectors();
    }

    private void verifyPackedVectors() throws Exception {
        Path result = Paths.get(System.getenv().getOrDefault(
                "ORACLE_RESULT", "/tmp/perfprep-packed-vector-result"));
        try {
            verifyFunctionality();
            verifyInstrumentControls();
            int metric = measureFullVectorTemporaryWrites();
            Files.write(result, ("status=ok\nmetric=" + metric + "\n")
                    .getBytes(StandardCharsets.UTF_8));
        } catch (Throwable failure) {
            String message = failure.getClass().getSimpleName() + ": "
                    + String.valueOf(failure.getMessage());
            message = message.replace('\n', ' ').replace('\r', ' ');
            Files.write(result, ("status=correctness\nnote=" + message + "\n")
                    .getBytes(StandardCharsets.UTF_8));
        }
    }

    private void verifyFunctionality() throws Exception {
        ObjectMapper mapper = new ObjectMapper();
        ObjectMapper binaryMapper = JsonMapper.builder()
                .withConfigOverride(float[].class,
                        config -> config.setFormat(JsonFormat.Value.forShape(JsonFormat.Shape.BINARY)))
                .withConfigOverride(double[].class,
                        config -> config.setFormat(JsonFormat.Value.forShape(JsonFormat.Shape.BINARY)))
                .build();

        float[] floats = new float[] {
                1.0f, -0.0f, Float.POSITIVE_INFINITY,
                Float.intBitsToFloat(0x7fc01234), -13.25f
        };
        double[] doubles = new double[] {
                -1.0d, -0.0d, Double.NEGATIVE_INFINITY,
                Double.longBitsToDouble(0x7ff8000000001234L), 0.0125d
        };

        String expectedFloats = mapper.writeValueAsString(
                Base64Variants.getDefaultVariant().encode(pack(floats), false));
        String expectedDoubles = mapper.writeValueAsString(
                Base64Variants.getDefaultVariant().encode(pack(doubles), false));

        require(expectedFloats.equals(binaryMapper.writeValueAsString(floats)),
                "root float binary JSON differs from packed network-order bytes");
        require(expectedDoubles.equals(binaryMapper.writeValueAsString(doubles)),
                "root double binary JSON differs from packed network-order bytes");

        String floatBeanText = mapper.writeValueAsString(new BinaryFloatBean(floats));
        String doubleBeanText = mapper.writeValueAsString(new BinaryDoubleBean(doubles));
        JsonNode floatBeanJson = mapper.readTree(floatBeanText);
        JsonNode doubleBeanJson = mapper.readTree(doubleBeanText);
        require(floatBeanJson.get("vector").asText().equals(
                Base64Variants.getDefaultVariant().encode(pack(floats), false)),
                "property annotation did not select packed float form");
        require(doubleBeanJson.get("vector").asText().equals(
                Base64Variants.getDefaultVariant().encode(pack(doubles), false)),
                "property annotation did not select packed double form");

        assertFloatBits(floats, mapper.readValue(expectedFloats, float[].class));
        assertDoubleBits(doubles, mapper.readValue(expectedDoubles, double[].class));
        assertFloatBits(floats, mapper.readValue(floatBeanText, BinaryFloatBean.class).vector);
        assertDoubleBits(doubles, mapper.readValue(doubleBeanText, BinaryDoubleBean.class).vector);

        require(mapper.writeValueAsString(new float[] { 1.0f, 2.0f }).startsWith("["),
                "default float array representation changed");
        require(mapper.writeValueAsString(new double[] { 1.0d, 2.0d }).startsWith("["),
                "default double array representation changed");

        String naturalJson = binaryMapper.writeValueAsString(new NaturalBean(floats, doubles));
        JsonNode naturalTree = mapper.readTree(naturalJson);
        require(naturalTree.get("floats").isArray() && naturalTree.get("doubles").isArray(),
                "property-level natural/array shape did not override binary defaults");

        requireRejects(mapper,
                mapper.writeValueAsString(Base64Variants.getDefaultVariant().encode(new byte[3], false)),
                float[].class, "float packed length not divisible by four was accepted");
        requireRejects(mapper,
                mapper.writeValueAsString(Base64Variants.getDefaultVariant().encode(new byte[7], false)),
                double[].class, "double packed length not divisible by eight was accepted");
    }

    private void verifyInstrumentControls() throws Exception {
        ObjectMapper mapper = new ObjectMapper();
        byte[] bytes = pack(makeFloats(VECTOR_LENGTH));
        String encoded = Base64Variants.getDefaultVariant().encode(bytes, false);

        ByteArrayOutputStream naiveOutput = new ByteArrayOutputStream();
        CountingGenerator naive = new CountingGenerator(mapper.getFactory().createGenerator(naiveOutput));
        naive.writeString(encoded);
        naive.close();
        require(naive.fullVectorTemporaryWrites == 1,
                "known-naive control was not observed");
        require(mapper.readTree(naiveOutput.toByteArray()).asText().equals(encoded),
                "known-naive control output was invalid");

        ByteArrayOutputStream carefulOutput = new ByteArrayOutputStream();
        CountingGenerator careful = new CountingGenerator(mapper.getFactory().createGenerator(carefulOutput));
        careful.writeBinary(Base64Variants.getDefaultVariant(), bytes, 0, bytes.length);
        careful.close();
        require(careful.fullVectorTemporaryWrites == 0 && careful.binaryWrites == 1,
                "known-careful control was misclassified");
        require(mapper.readTree(carefulOutput.toByteArray()).asText().equals(encoded),
                "known-careful control output was invalid");
    }

    private int measureFullVectorTemporaryWrites() throws Exception {
        ObjectMapper mapper = new ObjectMapper();
        float[] floats = makeFloats(VECTOR_LENGTH);
        double[] doubles = makeDoubles(VECTOR_LENGTH);
        List<PairBean> payload = new ArrayList<>();
        for (int i = 0; i < VECTOR_COUNT; i++) {
            payload.add(new PairBean(floats, doubles));
        }

        ByteArrayOutputStream output = new ByteArrayOutputStream();
        CountingGenerator generator = new CountingGenerator(mapper.getFactory().createGenerator(output));
        mapper.writeValue(generator, payload);

        JsonNode root = mapper.readTree(output.toByteArray());
        require(root.isArray() && root.size() == VECTOR_COUNT,
                "measured serialization produced the wrong container shape");
        for (JsonNode item : root) {
            assertFloatBits(floats, mapper.treeToValue(item.get("floats"), float[].class));
            assertDoubleBits(doubles, mapper.treeToValue(item.get("doubles"), double[].class));
        }
        return generator.fullVectorTemporaryWrites;
    }

    private static float[] makeFloats(int length) {
        float[] values = new float[length];
        for (int i = 0; i < length; i++) {
            values[i] = (float) (Math.sin(i * 0.125d) * 1000.0d + i * 0.25d);
        }
        return values;
    }

    private static double[] makeDoubles(int length) {
        double[] values = new double[length];
        for (int i = 0; i < length; i++) {
            values[i] = Math.cos(i * 0.0625d) * 100000.0d - i * 0.125d;
        }
        return values;
    }

    private static byte[] pack(float[] values) {
        ByteBuffer buffer = ByteBuffer.allocate(values.length * Float.BYTES)
                .order(ByteOrder.BIG_ENDIAN);
        for (float value : values) buffer.putInt(Float.floatToIntBits(value));
        return buffer.array();
    }

    private static byte[] pack(double[] values) {
        ByteBuffer buffer = ByteBuffer.allocate(values.length * Double.BYTES)
                .order(ByteOrder.BIG_ENDIAN);
        for (double value : values) buffer.putLong(Double.doubleToLongBits(value));
        return buffer.array();
    }

    private static void assertFloatBits(float[] expected, float[] actual) {
        require(actual != null && expected.length == actual.length, "float vector length mismatch");
        for (int i = 0; i < expected.length; i++) {
            require(Float.floatToIntBits(expected[i]) == Float.floatToIntBits(actual[i]),
                    "float vector differs at index " + i);
        }
    }

    private static void assertDoubleBits(double[] expected, double[] actual) {
        require(actual != null && expected.length == actual.length, "double vector length mismatch");
        for (int i = 0; i < expected.length; i++) {
            require(Double.doubleToLongBits(expected[i]) == Double.doubleToLongBits(actual[i]),
                    "double vector differs at index " + i);
        }
    }

    private static void requireRejects(ObjectMapper mapper, String json, Class<?> type,
            String message) throws Exception {
        try {
            mapper.readValue(json, type);
        } catch (JsonMappingException expected) {
            return;
        }
        throw new AssertionError(message);
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}
