use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyBytes;

/// Releases the Python GIL (`py.allow_threads`) so multi-threaded Rust executes <50ms concurrently.
#[pyfunction]
fn process_payload<'py>(py: Python<'py>, input: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
    let owned = input.to_vec();
    let out = py
        .allow_threads(move || compute_core::process_payload_bytes(&owned))
        .map_err(|e| PyValueError::new_err(e.to_string()))?;
    Ok(PyBytes::new(py, &out))
}

#[pymodule]
fn rust_compute_py(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(process_payload, m)?)?;
    Ok(())
}
