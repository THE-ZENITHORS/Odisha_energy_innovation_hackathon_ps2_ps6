# Smart-meter Analysis datasets

The `sample/` directory is reserved for clearly identified synthetic demonstration datasets. The `processed/` directory is reserved for outputs created by preprocessing workflows. Both directories are currently empty; no dataset files are included in the project.

The application currently imports CSV readings through the **Data management** page; it does not read DuckDB links or database files directly. Required CSV columns are `meter_id`, `timestamp`, and `energy_kwh`. Optional columns are `voltage`, `current`, `power_factor`, `feeder_id`, and `consumer_category`. See the [root README](../README.md) for upload and validation details.

Never label real utility readings as synthetic. Mark only generated/test readings as demonstration data when importing.
