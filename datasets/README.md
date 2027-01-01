# Fictional demonstration data

The generator creates 10 fictional manufacturers, 30 sample medicines, 100 batches and 200 verification scenarios. All names and records are synthetic. They have no connection to real manufacturers or medicines.

Run `python -m scripts.init_db` to initialize the database and generate 60 labeled PNG packages. Images are simple illustrations marked DEMO and NOT FOR MEDICAL USE. The generator uses random seed 42 for quantities and accepts an explicit reference date through `database.seed.seed` for repeatable date scenarios. The default reference date is today.

Seeding skips an existing demo registry identified by its first demo code. Use a new database path through PHARMATRACE_DB to generate an independent dataset. Scenarios include matches, unknown batches, mismatched manufacturers, invalid dates, expired batches and missing packaging.
