# SatQuery AI — instructions for future sessions

Read `PROJECT_PROGRESS.md` before any development work, then read the relevant documents under `docs/`. Update `PROJECT_PROGRESS.md` after every development phase and whenever a material blocker or verification result changes. Preserve earlier evidence and record the date, commands, results, changed files, requirement IDs, and next action.

Use only these statuses: NOT_STARTED, IN_PROGRESS, BLOCKED, IMPLEMENTED_UNVERIFIED, VERIFIED. A plan is not an implementation. Mark a functional requirement VERIFIED only with reproducible execution or evaluation evidence; document checks verify documents only.

Track all R01–R18 requirements individually in `docs/ISRO_REQUIREMENTS.md`. Never fabricate predictions, model outputs, training runs, metrics, dataset access, hardware results, or confidence. Clearly label estimates, proposed designs, third-party results, and local measurements. Unsupported inputs or unavailable models must produce explicit errors or abstention.

Work only on the phase authorized by the user. Phase 0 permits research and documentation only. Do not begin Phase 1 until requested. Do not install large dependencies, acquire full datasets, or download weights without authorization for that phase. Preserve user work and keep credentials, datasets, checkpoints, and private ISRO imagery out of source control.

Use source-specific licenses and pinned dataset/model revisions; verify preprocessing and band order before model use. Never treat RGB conversion as validation of SAR or multispectral understanding. Joint analysis must demonstrably consume both modalities; temporal analysis must consume both dates. Keep training, validation, benchmark, and test geography separate.

Record model/checkpoint hashes, input hashes, preprocessing, routing decisions, seeds, metrics, hardware, uncertainty method, limitations, and failures. Run checks appropriate to each change. Maintain reproducible setup, evaluation, and demonstration instructions as implementation develops.
