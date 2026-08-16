use std::io::Cursor;
use std::sync::Arc;

use arrow_array::builder::{
    BinaryDictionaryBuilder, FixedSizeBinaryDictionaryBuilder, PrimitiveDictionaryBuilder,
    StringDictionaryBuilder,
};
use arrow_array::types::{Int32Type, UInt32Type};
use arrow_array::{Array, ArrayRef, DictionaryArray, RecordBatch, StringArray};
use arrow_ipc::reader::StreamReader;
use arrow_ipc::writer::{DictionaryHandling, IpcWriteOptions, StreamWriter};
use arrow_schema::{DataType, Field, Schema};

const REQUIRED_RATIO: usize = 5;
const BATCHES: usize = 20;
const VALUES_PER_BATCH: usize = 32;
const VALUE_BYTES: usize = 512;

fn check_builder_apis() -> Result<(), String> {
    let mut strings = StringDictionaryBuilder::<Int32Type>::new();
    strings.append("first").map_err(|e| e.to_string())?;
    let first = strings.finish_preserve_values();
    strings.append("second").map_err(|e| e.to_string())?;
    let second = strings.finish_preserve_values();
    if first.values().len() != 1 || second.values().len() != 2 {
        return Err("string finish_preserve_values did not preserve values".into());
    }

    let mut binary = BinaryDictionaryBuilder::<Int32Type>::new();
    binary.append(b"first").map_err(|e| e.to_string())?;
    let _ = binary.finish_preserve_values();
    binary.append(b"second").map_err(|e| e.to_string())?;
    if binary.finish_preserve_values().values().len() != 2 {
        return Err("binary finish_preserve_values did not preserve values".into());
    }

    let mut fixed = FixedSizeBinaryDictionaryBuilder::<Int32Type>::new(4);
    fixed.append_value(b"aaaa");
    let _ = fixed.finish_preserve_values();
    fixed.append_value(b"bbbb");
    if fixed.finish_preserve_values().values().len() != 2 {
        return Err("fixed-size finish_preserve_values did not preserve values".into());
    }

    let mut primitive = PrimitiveDictionaryBuilder::<Int32Type, UInt32Type>::new();
    primitive.append(10).map_err(|e| e.to_string())?;
    let _ = primitive.finish_preserve_values();
    primitive.append(20).map_err(|e| e.to_string())?;
    if primitive.finish_preserve_values().values().len() != 2 {
        return Err("primitive finish_preserve_values did not preserve values".into());
    }
    Ok(())
}

fn make_batches() -> Result<(Arc<Schema>, Vec<RecordBatch>, Vec<Vec<String>>), String> {
    let schema = Arc::new(Schema::new(vec![Field::new(
        "dictionary",
        DataType::Dictionary(Box::new(DataType::Int32), Box::new(DataType::Utf8)),
        false,
    )]));
    let mut builder = StringDictionaryBuilder::<Int32Type>::new();
    let mut batches = Vec::with_capacity(BATCHES);
    let mut expected = Vec::with_capacity(BATCHES);

    for batch_index in 0..BATCHES {
        let mut batch_values = Vec::with_capacity(VALUES_PER_BATCH + 2);
        if batch_index > 0 {
            let reused = format!("value-{0:04}-{1}", 0, "x".repeat(VALUE_BYTES));
            builder.append(&reused).map_err(|e| e.to_string())?;
            batch_values.push(reused);
        }
        for value_index in 0..VALUES_PER_BATCH {
            let id = batch_index * VALUES_PER_BATCH + value_index;
            let value = format!("value-{id:04}-{}", "x".repeat(VALUE_BYTES));
            builder.append(&value).map_err(|e| e.to_string())?;
            batch_values.push(value);
        }
        if batch_index > 1 {
            let reused = format!(
                "value-{0:04}-{1}",
                (batch_index - 1) * VALUES_PER_BATCH,
                "x".repeat(VALUE_BYTES)
            );
            builder.append(&reused).map_err(|e| e.to_string())?;
            batch_values.push(reused);
        }

        let array = builder.finish_preserve_values();
        let batch = RecordBatch::try_new(schema.clone(), vec![Arc::new(array) as ArrayRef])
            .map_err(|e| e.to_string())?;
        batches.push(batch);
        expected.push(batch_values);
    }
    Ok((schema, batches, expected))
}

fn write_stream(
    schema: &Arc<Schema>,
    batches: &[RecordBatch],
    handling: DictionaryHandling,
) -> Result<Vec<u8>, String> {
    let options = IpcWriteOptions::default().with_dictionary_handling(handling);
    let mut bytes = Vec::new();
    let mut writer = StreamWriter::try_new_with_options(&mut bytes, schema, options)
        .map_err(|e| e.to_string())?;
    for batch in batches {
        writer.write(batch).map_err(|e| e.to_string())?;
    }
    writer.finish().map_err(|e| e.to_string())?;
    drop(writer);
    Ok(bytes)
}

fn verify_stream(bytes: &[u8], expected: &[Vec<String>]) -> Result<(), String> {
    let reader = StreamReader::try_new(Cursor::new(bytes), None).map_err(|e| e.to_string())?;
    let decoded = reader
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| e.to_string())?;
    if decoded.len() != expected.len() {
        return Err(format!(
            "decoded {} batches, expected {}",
            decoded.len(),
            expected.len()
        ));
    }
    for (batch_index, (batch, expected_values)) in decoded.iter().zip(expected).enumerate() {
        let dictionary = batch
            .column(0)
            .as_any()
            .downcast_ref::<DictionaryArray<Int32Type>>()
            .ok_or_else(|| "reader did not produce an Int32 dictionary".to_string())?;
        let actual = dictionary
            .downcast_dict::<StringArray>()
            .ok_or_else(|| "dictionary values were not Utf8".to_string())?
            .into_iter()
            .map(|v| v.unwrap().to_string())
            .collect::<Vec<_>>();
        if actual != *expected_values {
            return Err(format!("decoded values differ in batch {batch_index}"));
        }
    }
    Ok(())
}

#[test]
fn harbor_delta_dictionary_oracle() {
    let result = (|| -> Result<(), String> {
        check_builder_apis()?;
        let (schema, batches, expected) = make_batches()?;
        let resend = write_stream(&schema, &batches, DictionaryHandling::Resend)?;
        let delta = write_stream(&schema, &batches, DictionaryHandling::Delta)?;
        verify_stream(&resend, &expected)?;
        verify_stream(&delta, &expected)?;

        println!(
            "HARBOR_METRIC resend_bytes={} delta_bytes={} required_ratio={}",
            resend.len(),
            delta.len(),
            REQUIRED_RATIO
        );
        if resend.len() >= delta.len() * REQUIRED_RATIO {
            println!("HARBOR_EFFICIENT");
        } else {
            println!("HARBOR_REGRESSED");
        }
        Ok(())
    })();

    if let Err(error) = result {
        println!("HARBOR_CORRECTNESS_ERROR={error}");
    }
}
