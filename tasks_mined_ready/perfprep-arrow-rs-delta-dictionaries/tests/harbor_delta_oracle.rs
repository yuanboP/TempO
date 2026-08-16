use std::io::Cursor;
use std::sync::Arc;

use arrow_array::builder::{BinaryDictionaryBuilder, FixedSizeBinaryDictionaryBuilder, PrimitiveDictionaryBuilder, StringDictionaryBuilder};
use arrow_array::types::{Int32Type, UInt32Type};
use arrow_array::{Array, DictionaryArray, Int32Array, RecordBatch, StringArray};
use arrow_ipc::reader::StreamReader;
use arrow_ipc::writer::{DictionaryHandling, IpcWriteOptions, StreamWriter};
use arrow_schema::{DataType, Field, Schema};

const INITIAL_VALUES: usize = 512;
const BATCH_COUNT: usize = 49;
const REQUIRED_RATIO: usize = 5;

fn value(index: usize) -> String {
    format!("value-{index:04}-{}", "x".repeat(180))
}

fn batches() -> Result<(Arc<Schema>, Vec<RecordBatch>), String> {
    let field = Field::new(
        "labels",
        DataType::Dictionary(Box::new(DataType::Int32), Box::new(DataType::Utf8)),
        false,
    );
    let schema = Arc::new(Schema::new(vec![field]));
    let all_values = (0..INITIAL_VALUES + BATCH_COUNT - 1)
        .map(value)
        .collect::<Vec<_>>();
    let mut result = Vec::with_capacity(BATCH_COUNT);

    for batch_index in 0..BATCH_COUNT {
        let dictionary_len = INITIAL_VALUES + batch_index;
        let keys = Int32Array::from(vec![
            0,
            17,
            (dictionary_len - 1) as i32,
            (dictionary_len / 2) as i32,
        ]);
        let dictionary_values = StringArray::from(
            all_values[..dictionary_len]
                .iter()
                .map(String::as_str)
                .collect::<Vec<_>>(),
        );
        let dictionary = DictionaryArray::<Int32Type>::try_new(keys, Arc::new(dictionary_values))
            .map_err(|error| error.to_string())?;
        result.push(
            RecordBatch::try_new(schema.clone(), vec![Arc::new(dictionary)])
                .map_err(|error| error.to_string())?,
        );
    }
    Ok((schema, result))
}

fn encode(
    schema: &Arc<Schema>,
    batches: &[RecordBatch],
    handling: DictionaryHandling,
) -> Result<Vec<u8>, String> {
    let options = IpcWriteOptions::default().with_dictionary_handling(handling);
    let mut output = Vec::new();
    {
        let mut writer = StreamWriter::try_new_with_options(&mut output, schema, options)
            .map_err(|error| error.to_string())?;
        for batch in batches {
            writer.write(batch).map_err(|error| error.to_string())?;
        }
        writer.finish().map_err(|error| error.to_string())?;
    }
    Ok(output)
}

fn verify(encoded: &[u8]) -> Result<(), String> {
    let reader = StreamReader::try_new(Cursor::new(encoded), None)
        .map_err(|error| error.to_string())?;
    let batches = reader
        .collect::<Result<Vec<_>, _>>()
        .map_err(|error| error.to_string())?;
    if batches.len() != BATCH_COUNT {
        return Err(format!("expected {BATCH_COUNT} batches, got {}", batches.len()));
    }

    for (batch_index, batch) in batches.iter().enumerate() {
        let dictionary = batch
            .column(0)
            .as_any()
            .downcast_ref::<DictionaryArray<Int32Type>>()
            .ok_or_else(|| "decoded column is not an Int32 dictionary".to_string())?;
        let expected_len = INITIAL_VALUES + batch_index;
        if dictionary.values().len() != expected_len {
            return Err(format!(
                "batch {batch_index}: expected dictionary length {expected_len}, got {}",
                dictionary.values().len()
            ));
        }
        let strings = dictionary
            .values()
            .as_any()
            .downcast_ref::<StringArray>()
            .ok_or_else(|| "decoded dictionary values are not Utf8".to_string())?;
        let newest = expected_len - 1;
        if strings.value(newest) != value(newest) {
            return Err(format!("batch {batch_index}: newest value did not round-trip"));
        }
        let decoded = dictionary
            .downcast_dict::<StringArray>()
            .ok_or_else(|| "dictionary value type mismatch".to_string())?;
        let expected = [0, 17, newest, expected_len / 2].map(value);
        for (actual, expected) in decoded.into_iter().zip(expected.iter()) {
            if actual != Some(expected.as_str()) {
                return Err(format!("batch {batch_index}: decoded values differ"));
            }
        }
    }
    Ok(())
}

fn verify_preserving_builders() -> Result<(), String> {
    let mut strings = StringDictionaryBuilder::<Int32Type>::new();
    strings.append("alpha").map_err(|error| error.to_string())?;
    strings.append("beta").map_err(|error| error.to_string())?;
    let first = strings.finish_preserve_values();
    if *first.keys().values() != [0, 1] || first.values().len() != 2 {
        return Err("string builder first finish is incorrect".to_string());
    }
    strings.append("beta").map_err(|error| error.to_string())?;
    strings.append("gamma").map_err(|error| error.to_string())?;
    let second = strings.finish_preserve_values();
    if *second.keys().values() != [1, 2] || second.values().len() != 3 {
        return Err("string builder did not preserve keys and values".to_string());
    }

    let mut binary = BinaryDictionaryBuilder::<Int32Type>::new();
    binary.append(b"aa").map_err(|error| error.to_string())?;
    let _ = binary.finish_preserve_values();
    binary.append(b"bb").map_err(|error| error.to_string())?;
    let binary_second = binary.finish_preserve_values();
    if *binary_second.keys().values() != [1] || binary_second.values().len() != 2 {
        return Err("binary builder did not preserve keys and values".to_string());
    }

    let mut fixed = FixedSizeBinaryDictionaryBuilder::<Int32Type>::new(3);
    fixed.append_value(b"one");
    let _ = fixed.finish_preserve_values();
    fixed.append_value(b"two");
    let fixed_second = fixed.finish_preserve_values();
    if *fixed_second.keys().values() != [1] || fixed_second.values().len() != 2 {
        return Err("fixed-size binary builder did not preserve keys and values".to_string());
    }

    let mut primitive = PrimitiveDictionaryBuilder::<Int32Type, UInt32Type>::new();
    primitive.append(10).map_err(|error| error.to_string())?;
    let _ = primitive.finish_preserve_values();
    primitive.append(20).map_err(|error| error.to_string())?;
    let primitive_second = primitive.finish_preserve_values();
    if *primitive_second.keys().values() != [1] || primitive_second.values().len() != 2 {
        return Err("primitive builder did not preserve keys and values".to_string());
    }
    Ok(())
}

#[test]
fn delta_dictionary_cost_contract() {
    let result = (|| -> Result<(), String> {
        verify_preserving_builders()?;
        let (schema, batches) = batches()?;
        let resend = encode(&schema, &batches, DictionaryHandling::Resend)?;
        let delta = encode(&schema, &batches, DictionaryHandling::Delta)?;

        verify(&resend)?;
        verify(&delta)?;

        println!(
            "HARBOR_METRIC resend_bytes={} delta_bytes={} required_ratio={}",
            resend.len(),
            delta.len(),
            REQUIRED_RATIO
        );
        if delta.len().saturating_mul(REQUIRED_RATIO) > resend.len() {
            println!("HARBOR_REGRESSED");
        } else {
            println!("HARBOR_EFFICIENT");
        }
        Ok(())
    })();

    if let Err(error) = result {
        println!("HARBOR_CORRECTNESS_ERROR={error}");
    }
}
