# Mapping: pipen historical fixes -> property tests

- repo: pipen
- branch: property-tests
- base: origin/master
- command: `/home/pwwang/github/pipen/.venv/bin/python -m pytest tests/property -p no:cacheprovider -o addopts="" -q`
- tests: 23
- note: "demonstrated" is left `pending`; pre-fix failure behaviour is described from fix commits and is not claimed as verified here.

## `tests/property/test_utils_properties.py::test_brief_list_order_invariant`

- invariant: brief_list compresses consecutive integers into ranges consistently regardless of input order.
- primary fix: `5206eb1d3abc5c10d39cc7a7fac090160cbc839f`
- pre-fix commit: `daa9e9bbf6688463fe9d1ece1d5f80a47c56101e`
- pre-fix buggy behaviour the test should expose: Unsorted input is not sorted before grouping, so ranges are not compressed and output depends on element order.
- related commits: (none)

## `tests/property/test_utils_properties.py::test_update_dict_merge_semantics`

- invariant: update_dict recursively merges nested mappings and, with try_list, merges dicts at aligned list positions without altering the new mapping.
- primary fix: `b62d33848a270ed95f5d7674105603cff10a3144`
- pre-fix commit: `d81b6f3357af848da2dcabae79ea297c36d89130`
- pre-fix buggy behaviour the test should expose: Without try_list support, merging lists replaces the whole list instead of merging dict elements at matching indices.
- related commits: (none)

## `tests/property/test_utils_properties.py::test_mark_get_marked_meta_contract`

- invariant: mark/get_marked round-trip arbitrary metadata on any class, including __meta__=None, and marks are not inherited by Proc/ProcGroup subclasses.
- primary fix: `42b52d8b02b7d5dd46014d3e73c88b4025047a66`
- pre-fix commit: `34deb54f390f622cd713131bd7677914f5095ada`
- pre-fix buggy behaviour the test should expose: When __meta__ exists but is None, mark/get_marked call .update/.get on None and crash.
- related commits: `34deb54f390f622cd713131bd7677914f5095ada`, `3a632edd468e4cb4a94f91f7a53d680cb9289c33`, `1ab9fc39a67a910d4ff0b46e9500718849aef765`

## `tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec`

- invariant: load_pipeline exposes configured argv while resolving a spec, sets workdir to config.workdir/<pipeline name>, and always restores sys.argv.
- primary fix: `be7eace0fe04af2ae779be85d87ef116f4d3e0a9`
- pre-fix commit: `eace1356f1fe10edbc97c523b96d776f6c853d10`
- pre-fix buggy behaviour the test should expose: The pipeline module is imported before sys.argv is replaced and/or the original argv is not restored.
- related commits: `eafd6aca31369174146edd806132f8fb66d7509b`, `eace1356f1fe10edbc97c523b96d776f6c853d10`, `398b89652b429d00d69741d0e0fd5eda01f6f6f8`, `1fa2f1e367864638f19539894940ddafc3c4e3b1`, `52782c7b8af2381d45084ed514181cf450501960`

## `tests/property/test_utils_properties.py::test_load_pipeline_pipen_instance_kwargs`

- invariant: load_pipeline on an existing Pipen instance folds kwargs into _kwargs/config, respects constructor workdir, and rejects non-pipeline inputs.
- primary fix: `66d885a0339abcfa0158c72847d66b9370152065`
- pre-fix commit: `3fde87c436424f57497dc004db9592c85eac5103`
- pre-fix buggy behaviour the test should expose: kwargs passed when loading an existing Pipen object are not merged into _kwargs, so config overrides are dropped.
- related commits: `200cddcb1abad216970c53fef3fb9253b9d8bab8`, `e85f0cd4a24719a8b9f768e051bfab186fe85755`, `2d32105511222cff2287e985708e80eba56276c7`

## `tests/property/test_utils_properties.py::test_get_mtime_regular_and_char_devices`

- invariant: get_mtime returns 0.0 for character devices and links to them while reporting regular-file mtime otherwise.
- primary fix: `6991e174f4a388ab91d504e59186901369157657`
- pre-fix commit: `8f8a82a691abe86b19de0de24cb6458a0c2c907b`
- pre-fix buggy behaviour the test should expose: Character devices such as /dev/null leak their filesystem mtime instead of returning 0.0.
- related commits: (none)

## `tests/property/test_utils_properties.py::test_fake_symlink_detection_and_mtime`

- invariant: Fake-symlink markers are recognized only for regular files of 8..4096 bytes with a marker prefix, and corrupt markers are plain files for get_mtime.
- primary fix: `aa83f0675efd3582de6eca3bb7ce632b0042a8b0`
- pre-fix commit: `f56e1a43ea3fec61362f65f1a6f6920c767bbcb4`
- pre-fix buggy behaviour the test should expose: Corrupt fake-symlink markers with invalid UTF-8 crash get_mtime instead of falling back to the plain-file mtime.
- related commits: `9dc031cc4c879acb58b32d5d3088db3f3da46aff`, `848a2fc1c644b0403aff3c633f4de4f599c64d4f`

## `tests/property/test_utils_properties.py::test_desc_from_docstring_inheritance`

- invariant: desc_from_docstring extracts the first paragraph and inherits it through Proc/Pipen base classes when a subclass has no docstring.
- primary fix: `3d6012682e8d461b7a84d21850ef8faf1b817320`
- pre-fix commit: `25c3075d13d40a7ca858043dbca0d76c03e79977`
- pre-fix buggy behaviour the test should expose: Subclasses without a docstring do not inherit the description summary from their base class.
- related commits: `1c4724f0a6436f57887bdb78e0913933fc21778e`

## `tests/property/test_pipen_proc_properties.py::test_set_data_wraps_str_and_bytes`

- invariant: set_data stores str/bytes input as a single-item list and passes other values/None through unchanged.
- primary fix: `1a6ec9660b03a9f4681b0b352595e9b641d31265`
- pre-fix commit: `08db202f3fa1fc7e805d23cf4f4a3637c11f486a`
- pre-fix buggy behaviour the test should expose: A string or bytes input is assigned directly as input_data instead of being wrapped in a one-element list.
- related commits: `60399da891abbbbe1d3a8d2469e675ebd5cb1c31`

## `tests/property/test_pipen_proc_properties.py::test_set_starts_validation_and_nesting`

- invariant: set_starts flattens nested sequences, preserves order when clear=False, and rejects duplicate or non-Proc starts with ProcDependencyError.
- primary fix: `2fc21cf59203e0e044e2cb05735752fec3d64d47`
- pre-fix commit: `38b326fb67646da9d5777d82e33020f9c34db36e`
- pre-fix buggy behaviour the test should expose: Non-Proc objects in starts are not rejected with the ProcDependencyError message and nested tuple starts are not flattened reliably.
- related commits: `f681babcd7a86c379e84bde75d1b4a98d5e9d97a`

## `tests/property/test_pipen_proc_properties.py::test_proc_name_resolution`

- invariant: Proc subclasses default to their own class name unless they explicitly declare a name, and invalid names raise PipenOrProcNameError.
- primary fix: `cae51aca4ab71ca2d1255cf3d7ccabce303225d2`
- pre-fix commit: `af39c763d3133e2f50cda938f113529a90812ea3`
- pre-fix buggy behaviour the test should expose: A subclass inheriting its parent name resets it even when it explicitly declares the same name, and invalid names may be slugified instead of rejected.
- related commits: `db91de3f1b5329f430a8a386160a887e27c76342`, `ee91fcf9337646084c41c1a460754bfb5d1f10e3`

## `tests/property/test_pipen_proc_properties.py::test_proc_subclass_option_inheritance`

- invariant: Proc subclassing recursively merges envs (as Diot) and list-of-dict plugin_opts/scheduler_opts while clearing inherited nexts.
- primary fix: `6e0403cc2eeab1e55bd2e0e364072ddb79d84c6d`
- pre-fix commit: `3f7c633c154c67945314c54d9dca1284ed60422c`
- pre-fix buggy behaviour the test should expose: Subclass options replace parent mappings/lists instead of merging nested dicts and list entries; nexts and envs types may be inherited incorrectly.
- related commits: `d9afc32936947fea932416409ef55c6dc0688cf0`, `962e1d1917c306cafa5387cfb67bc2205ed4006e`, `553b0998a72c32cd19e403f4369ff13f6a221c69`, `884f595dafebea1ac63bba2fd32c7b78d4a8ee3f`

## `tests/property/test_pipen_proc_properties.py::test_proc_gc_output_sorted_by_index`

- invariant: Proc.gc stores output_data rows sorted by job index regardless of the jobs list/completion order.
- primary fix: `a650f53835a8880e5ebdb6d238ae89d80c435a83`
- pre-fix commit: `e7f961879afcb56e83fa7bc5ced1c2431a62dd76`
- pre-fix buggy behaviour the test should expose: output_data rows follow self.jobs order instead of job index order.
- related commits: (none)

## `tests/property/test_pipen_proc_properties.py::test_job_log_indicator_uses_proc_size`

- invariant: Job.log formats its index indicator width and denominator from proc.size, independent of len(proc.jobs).
- primary fix: `f264141341de6d56b2547c5297ab8775e80ef77f`
- pre-fix commit: `69fc4e701a2e94b4c4ce4d1e1275f2b4d7294957`
- pre-fix buggy behaviour the test should expose: Job.log uses len(proc.jobs) to decide whether to show an index indicator, hiding or mis-sizing it while jobs are being prepared.
- related commits: (none)

## `tests/property/test_pipen_proc_properties.py::test_proc_log_format_error_handling`

- invariant: Proc.log raises the original formatting error type with repr of message/args and no chained cause; valid formats log formatted text.
- primary fix: `6d7d50dda17d025ea750e5bc2d9cba43a4d62e40`
- pre-fix commit: `a94c51a5ad0c701ff5afda9397255a871329a5ed`
- pre-fix buggy behaviour the test should expose: Only TypeError is caught, so malformed formats raising ValueError escape without context and formatting errors lack repr details.
- related commits: `d351be00c98befe4077323b893b7f351351a823f`

## `tests/property/test_pipen_proc_properties.py::test_job_prepare_no_script_calls_hook_with_output`

- invariant: Job.prepare computes job.output and invokes on_job_init with default cmd ("true",) even when the process has no script.
- primary fix: `16164abbc3af0b5df24c927e19b49317a5cee453`
- pre-fix commit: `266d955643e48dd6c00b5ef5fab0940170d5e867`
- pre-fix buggy behaviour the test should expose: When no script is specified, prepare returns early, leaving cmd unset and skipping on_job_init.
- related commits: `1351d2bf7d06ded41d49a05cc6dfeb503305074a`, `74f4f00cbaaa0ac0aa888655f2dbe0cd58618646`

## `tests/property/test_pipen_proc_properties.py::test_pipen_setup_hook_runs_once_for_subclass_and_base`

- invariant: Pipen.SETUP is a global one-time flag so on_setup fires once across subclass and base pipeline construction.
- primary fix: `b9c13c113deff08aebd3ba1ff4afcde340b1152c`
- pre-fix commit: `615fd3e3afa16a6432a6e80aeffc309ac9dbb51e`
- pre-fix buggy behaviour the test should expose: Using self.__class__.SETUP lets a subclass instance set only the subclass flag while Pipen.SETUP stays False, invoking on_setup again for a base instance.
- related commits: `7865f804832621d1a6156b9c282c50cbf47693b1`, `972d0ac7387cb6e400daa87ac0035cd76818f233`, `b8f59915f9c085b020d7bbea9f8804cf2a0780c8`

## `tests/property/test_pipen_proc_properties.py::test_procgroup_add_proc_no_duplicate_starts`

- invariant: ProcGroup.add_proc registers a process once, never duplicates starts, rejects reserved names, and tolerates None-returning decorated methods.
- primary fix: `6c0e4327419f20bc8487231a3a46622170890488`
- pre-fix commit: `eb42ff04be35556178db057ac3cb75032e7df7a6`
- pre-fix buggy behaviour the test should expose: Adding the same process twice appends it to starts again.
- related commits: `51769ec44218e58ad51a7854447df9d835ff096d`, `4e6219f69bae058d2d5d234867fac3c14d74632d`, `6c7520b60dc30f0f1a7c287dc7da1621e6733e3d`

## `tests/property/test_pipen_proc_properties.py::test_template_engine_exception_name_and_lookup`

- invariant: WrongTemplateEngineTypeError has the corrected name and unknown template engine names raise NoSuchTemplateEngineError.
- primary fix: `92156a69c4ca2648017af65c970b1fc7ba95084e`
- pre-fix commit: `c2bd5ff0e21b95458a363faedf1855f545d799e2`
- pre-fix buggy behaviour the test should expose: The exception class is misspelled WrongTemplateEnginTypeError so importing/raising the corrected class fails.
- related commits: (none)

## `tests/property/test_channel_properties.py::test_expand_dir_preserves_columns_and_order`

- invariant: expand_dir expands the selected column in place without adding columns and preserves other column values and sorted order.
- primary fix: `8eaf66190cec51010880d5ae7c0efba7b915f272`
- pre-fix commit: `a581093e33dc80bb3e2a07b44d065f493f65e883`
- pre-fix buggy behaviour the test should expose: Using .loc with a positional column index adds a new column label instead of updating the selected column.
- related commits: (none)

## `tests/property/test_scheduler_properties.py::test_gbatch_init_proc_export_dir_and_labels`

- invariant: GbatchScheduler.init_proc mounts workdir+outdir, lowercases labels, maps export_dir to outdir/<proc> including proc name in mounted path, and rejects non-gs outdir.
- primary fix: `9c57c1d8d4cad7e5d29879165bbd79ab0f19861d`
- pre-fix commit: `afd7df31ed00976909b7886f8d05915e7dd06da0`
- pre-fix buggy behaviour the test should expose: The mounted export directory omits the proc-name suffix and mount paths/config are handled inconsistently before the refactor.
- related commits: `cf662deb914c605529836f3a2c8a78c36f5fee0a`, `79eb751ef9e4c85731f14a5c8908cd3a89bd1612`, `de4d69ab734aa3cb81823570c03048fce5685d23`, `37f941c93c5d105e106b52bd78aa9fca3dc79391`

## `tests/property/test_scheduler_properties.py::test_scheduler_fs_shared_contract`

- invariant: Scheduler classes expose fs_shared True for local/sge/slurm/ssh and False for gbatch/container.
- primary fix: `044193bee5948c9c904c129bf028ffdda010d094`
- pre-fix commit: `6e5d44fe05b2c70e278e2d0d210c2031833a91a1`
- pre-fix buggy behaviour the test should expose: Schedulers lack an fs_shared flag, so shared versus remote-filesystem behavior cannot be distinguished.
- related commits: (none)

## `tests/property/test_scheduler_properties.py::test_gbatch_init_proc_cleanup_does_not_mask_error`

- invariant: A failing scheduler cleanup during GbatchScheduler.init_proc does not mask the original validation error.
- primary fix: `f56e1a43ea3fec61362f65f1a6f6920c767bbcb4`
- pre-fix commit: `264a4fb01d176f2f3b59686c95c4b5913baa79b1`
- pre-fix buggy behaviour the test should expose: Teardown cleanup is not invoked/suppressed when init_proc fails, so either the cleanup hook never runs or a teardown error masks the original ValueError.
- related commits: (none)

## Per-commit mapping

| sha | date | module | subject | test / reason |
| --- | --- | --- | --- | --- |
| `665a94e5a5bcacd244fc23f23bb9a9b52d8a4801` | 2026-12-04 | - | fix: deploy docs only from master and require xqute>=2.3 (#200) | reason: docs/CI workflow and xqute dependency floor only - no runtime module change |
| `4cc139566575c9e0aa4bd2d6b42e5e5e111f586c` | 2026-12-04 | pipen/version.py | 1.3.0 (#199) | reason: release/version bump only - no runtime change |
| `a5d0cefc92f58a8591291ba095870fbfababec2c` | 2026-12-04 | - | docs(container): image paths and the apptainer runscript requirement (#198) | reason: docs/CI workflow only - no runtime change |
| `43c3fe4e010c216f3766784b9c1dd2844e95eb8d` | 2026-12-04 | - | test: pin workdir/outdir path placement for every cloud combination (#197) | reason: tests only - no package runtime change |
| `b59d5f1a21777fce37ebbd903ac5910404aec65d` | 2026-12-04 | - | docs(cloud): a cloud output path needs a cloud-aware writer, or pipen-gcs (#196) | reason: docs/CI workflow only - no runtime change |
| `3563b6f049ccabe9043bd2ce14405da49e2ec7db` | 2026-12-04 | - | test: guard the gbatch mount rules and simulate sge/container/ssh (#195) | reason: tests only - no package runtime change |
| `aa83f0675efd3582de6eca3bb7ce632b0042a8b0` | 2026-12-03 | pipen/_job_caching.py | fix: address pre-release review findings (teardown masking, corrupt fake-symlink crash) (#193) | tests/property/test_utils_properties.py::test_fake_symlink_detection_and_mtime |
| `f56e1a43ea3fec61362f65f1a6f6920c767bbcb4` | 2026-12-03 | pipen/_job_caching.py | fix: xqute 2.3.0 compatibility, resource cleanup, and local fast paths for cache checks (#192) | tests/property/test_scheduler_properties.py::test_gbatch_init_proc_cleanup_does_not_mask_error |
| `6991e174f4a388ab91d504e59186901369157657` | 2026-09-18 | pipen/utils.py | fix: handle mtime for character devices in get_mtime function | tests/property/test_utils_properties.py::test_get_mtime_regular_and_char_devices |
| `8f8a82a691abe86b19de0de24cb6458a0c2c907b` | 2026-09-18 | - | fix(test): add google-cloud-storage dependency for development | reason: test dependency metadata only - no runtime change |
| `92c1b75b93dadbfb855dca31a0f9af4e7515d2bc` | 2026-08-30 | pipen/_job_caching.py | style: fix code lines too long | reason: typing/lint/style only - no runtime change |
| `6d7d50dda17d025ea750e5bc2d9cba43a4d62e40` | 2026-08-30 | pipen/proc.py | fix: enhance log message formatting error handling and add corresponding test | tests/property/test_pipen_proc_properties.py::test_proc_log_format_error_handling |
| `d351be00c98befe4077323b893b7f351351a823f` | 2026-08-21 | pipen/proc.py | fix: improve error handling for log message formatting | tests/property/test_pipen_proc_properties.py::test_proc_log_format_error_handling |
| `044193bee5948c9c904c129bf028ffdda010d094` | 2026-08-05 | pipen/job.py | fix: update output directory creation for shared file systems in Job class | tests/property/test_scheduler_properties.py::test_scheduler_fs_shared_contract |
| `9c57c1d8d4cad7e5d29879165bbd79ab0f19861d` | 2026-08-05 | pipen/scheduler.py | fix: refactor export directory handling for GbatchScheduler and ContainerScheduler | tests/property/test_scheduler_properties.py::test_gbatch_init_proc_export_dir_and_labels |
| `2b181e5676cefc78cca7cd2eedd7c62852898aff` | 2026-08-05 | pipen/_job_caching.py | style: fix coding styles and typings | reason: typing/lint/style only - no runtime change |
| `1a6ec9660b03a9f4681b0b352595e9b641d31265` | 2026-07-14 | pipen/pipen.py | fix: handle string and bytes input in set_data method | tests/property/test_pipen_proc_properties.py::test_set_data_wraps_str_and_bytes |
| `08db202f3fa1fc7e805d23cf4f4a3637c11f486a` | 2026-07-14 | pipen/pipen.py | fix: validate input data length in set_data method | reason: superseded by set_data named-argument refactor; input-length validation regressed in current code (see NEW_BUGS.md) |
| `cae51aca4ab71ca2d1255cf3d7ccabce303225d2` | 2026-03-05 | pipen/proc.py | fix: ensure Proc class name is set correctly when parent name matches | tests/property/test_pipen_proc_properties.py::test_proc_name_resolution |
| `4f7010c3dac347a78b9dd84906e95a8c6dad0410` | 2026-01-12 | pipen/job.py | fix: handle potential rate limit errors when creating output directories | reason: cloud output directory creation rate-limit handling requires cloud storage backend; not offline |
| `a650f53835a8880e5ebdb6d238ae89d80c435a83` | 2026-01-12 | pipen/proc.py | fix: sort jobs by index before storing output data in DataFrame | tests/property/test_pipen_proc_properties.py::test_proc_gc_output_sorted_by_index |
| `f264141341de6d56b2547c5297ab8775e80ef77f` | 2026-01-11 | pipen/job.py | fix: use proc.size instead of len(jobs) to detect the size of procs to accruately detect it due to async operations | tests/property/test_pipen_proc_properties.py::test_job_log_indicator_uses_proc_size |
| `99c7a926c4b2c248ab46a1173313fbf8c4b9997d` | 2025-12-29 | pipen/channel.py | style: fix type annotation and flake8 issues | reason: typing/lint/style only - no runtime change |
| `6b77b676ef375bdad09643f322782898c032e631` | 2025-12-29 | pipen/progressbar.py | fix: improve job retry handling in ProcPBar and simplify success/failure updates | reason: progress-bar retry handling requires live enlighten subcounter state; no offline invariant |
| `42c2d3b239c81a96924d68e8ec88522b48f46c4b` | 2025-12-16 | pipen/progressbar.py | fix: defer setting bar_format to prevent ValueError when rendering counter | reason: progress-bar bar_format deferral requires live enlighten counter rendering; no offline invariant |
| `16164abbc3af0b5df24c927e19b49317a5cee453` | 2025-12-15 | pipen/job.py | fix: make sure on_job_init() hook is called when no script was specified | tests/property/test_pipen_proc_properties.py::test_job_prepare_no_script_calls_hook_with_output |
| `1351d2bf7d06ded41d49a05cc6dfeb503305074a` | 2025-12-15 | pipen/job.py | fix: make sure job.output is computed before on_job_init() hook | tests/property/test_pipen_proc_properties.py::test_job_prepare_no_script_calls_hook_with_output |
| `92156a69c4ca2648017af65c970b1fc7ba95084e` | 2025-12-15 | pipen/exceptions.py | fix: correct typo in WrongTemplateEngineTypeError class name | tests/property/test_pipen_proc_properties.py::test_template_engine_exception_name_and_lookup |
| `e7d464debc7df287f31332e9a8df97a4d4d59ae2` | 2025-12-10 | pipen/pluginmgr.py | fix: fix job progress bar not showing when jobs are being prepared | reason: progress-bar updates during async job preparation require live job execution; no offline invariant |
| `5206eb1d3abc5c10d39cc7a7fac090160cbc839f` | 2025-12-09 | pipen/utils.py | fix: sort input list in brief_list function for consistent output | tests/property/test_utils_properties.py::test_brief_list_order_invariant |
| `b5a43ea823f77016f73ea59d51309eb08b565ab6` | 2025-12-01 | pipen/pluginmgr.py | fix: fix progress bar for jobs with submission skipped | reason: progress-bar submission-skipped state requires live job progress rendering; no offline invariant |
| `5cdddcc374cfe2b29edf38ae4417635a0dd07c76` | 2025-12-01 | pipen/_job_caching.py | fix: update caching logic to handle missing signature files more gracefully | reason: missing job signature handling requires xqute job caching lifecycle; not offline |
| `d4755d8f80fb9c183c5e94b44c48abcfcdb4062a` | 2025-11-30 | - | fix: update build system requirements to use poetry-core | reason: packaging build-system metadata only - no runtime change |
| `9dc031cc4c879acb58b32d5d3088db3f3da46aff` | 2025-11-30 | pipen/utils.py | fix: enhance symlink check by validating file size before download | tests/property/test_utils_properties.py::test_fake_symlink_detection_and_mtime |
| `c5c8653163404665e4c6b74eefa04c2152fe1b18` | 2025-11-28 | pipen/_job_caching.py | fix: ensure directory creation does not fail if rmtree encounters an error | reason: job output cleanup/rmtree error handling requires job caching filesystem lifecycle; not offline |
| `b9c13c113deff08aebd3ba1ff4afcde340b1152c` | 2025-10-27 | pipen/pipen.py | fix: update class reference for setup state to make sure on_setup hook only executes once | tests/property/test_pipen_proc_properties.py::test_pipen_setup_hook_runs_once_for_subclass_and_base |
| `ca5469a1d9cb5df2bb58cf73892ba99c7eaac323` | 2025-08-26 | pipen/pluginmgr.py | fix: handle potential error when reading stderr file | reason: plugin stderr handling requires a failed job with unsynced stderr; not offline |
| `5864bcce5bbb2849094a58b6ff9428400fe4c8cb` | 2025-08-19 | examples/example.py | style: fix styles in example scripts | reason: example/tutorial script only - not library runtime |
| `b62d33848a270ed95f5d7674105603cff10a3144` | 2025-08-19 | pipen/proc.py | fix: fix scheduler_opts of processes not full inheriting from pipeline | tests/property/test_utils_properties.py::test_update_dict_merge_semantics |
| `7be36bad22c8f895b165803aec42d08bb9a16a0f` | 2025-08-13 | examples/plugin-example.py | fix: update on_job_polling signature to include counter parameter | reason: example/tutorial script only - not library runtime |
| `9a4276c995a8fc7a79eee07a3b1346d5fff87c0d` | 2025-08-13 | pipen/pluginmgr.py | fix: update on_job_polling signature to include counter parameter | reason: plugin hook signature change for job polling requires live scheduler polling loop; no offline invariant |
| `9ebdcdcbe1720efab1bb9eb6552e42c7e06f4881` | 2025-08-11 | pipen/_job_caching.py | chore: fix no argument ignore errors for path.rmtree | reason: path.rmtree ignore-errors cleanup requires job output clearing lifecycle; not offline |
| `cf662deb914c605529836f3a2c8a78c36f5fee0a` | 2025-08-11 | pipen/scheduler.py | fix: mapping the pipeline workdir for gbatch scheduler instead of process workdir to enable communications between processes | tests/property/test_scheduler_properties.py::test_gbatch_init_proc_export_dir_and_labels |
| `79eb751ef9e4c85731f14a5c8908cd3a89bd1612` | 2025-08-08 | pipen/scheduler.py | fix: lowercase labels in GbatchScheduler | tests/property/test_scheduler_properties.py::test_gbatch_init_proc_export_dir_and_labels |
| `848a2fc1c644b0403aff3c633f4de4f599c64d4f` | 2025-07-24 | pipen/utils.py | fix: optimize path_is_symlink function to check fake symlink faster | tests/property/test_utils_properties.py::test_fake_symlink_detection_and_mtime |
| `de4d69ab734aa3cb81823570c03048fce5685d23` | 2025-07-15 | pipen/scheduler.py | fix: update mounted directory paths for GbatchScheduler | tests/property/test_scheduler_properties.py::test_gbatch_init_proc_export_dir_and_labels |
| `6c0e4327419f20bc8487231a3a46622170890488` | 2025-05-10 | pipen/procgroup.py | fix: prevent adding processes to starts if already included | tests/property/test_pipen_proc_properties.py::test_procgroup_add_proc_no_duplicate_starts |
| `d991b12c2cd6ac2c1be639ddba1db886c53c8602` | 2025-04-17 | examples/caching.py | docs: fix outfile in the caching example | reason: example/tutorial script only - not library runtime |
| `a2015047b026d56618a4b1a944d45aaeb2fdb7a3` | 2025-03-13 | pipen/progressbar.py | fix: handle exceptions (KeyboardInterrupt) when closing counters in progress bar (enlighten v1.14) | reason: progress-bar counter close/KeyboardInterrupt handling requires live enlighten manager; no offline invariant |
| `f414d881dde5046d60e3b45c6112b07b002315b8` | 2025-03-13 | pipen/job.py | fix: ensure iterables other than list/tuple are treated correctly as files/dirs | reason: Job input files/dirs iterable handling requires job input preparation; not covered by prepare-hook property |
| `293b3b6fa10f59de32d03fa05b97204b688d1272` | 2025-03-05 | pipen/_job_caching.py | fix: handle None input case in job caching logic | reason: None input handling in job cache signature requires job caching lifecycle; not offline |
| `37f941c93c5d105e106b52bd78aa9fca3dc79391` | 2025-03-03 | pipen/scheduler.py | fix: update mountPath index for taskSpec volumes in GbatchScheduler | tests/property/test_scheduler_properties.py::test_gbatch_init_proc_export_dir_and_labels |
| `e0445241dc1b03fe44c103c66df040b2402dd3b7` | 2025-03-03 | pipen/job.py | fix: only create mounted output directory when no MOUNTED_OUTDIR with scheduler | reason: scheduler-specific MOUNTED_OUTDIR output-dir creation depends on mounted runtime environment; no offline invariant |
| `74f4f00cbaaa0ac0aa888655f2dbe0cd58618646` | 2025-03-01 | pipen/job.py | fix: initialize cmd with a default value to prevent errors when no script is provided | tests/property/test_pipen_proc_properties.py::test_job_prepare_no_script_calls_hook_with_output |
| `eafd6aca31369174146edd806132f8fb66d7509b` | 2025-02-27 | pipen/pipen.py | fix: update workdir path to include pipeline name in Pipen class | tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec |
| `803df6e60ca80f979483f3281182bcab349475ca` | 2025-02-27 | examples/cloudwdir.py | fix: simplify dotenv loading in cloud workdir and gbatch examples | reason: example/tutorial script only - not library runtime |
| `5ba283f094f64f64673f8b2087c7431e17bb5303` | 2025-01-24 | pipen/pipen.py | fix: change the input/output path from resolved to absolute for symlinks | reason: symlink input/output absolute path conversion requires job input preparation; not covered by symlink detection property |
| `efe03b3f8365784a95b045eccc24ca5fada46adb` | 2025-01-15 | - | style: fix style issues in test files | reason: tests only - no package runtime change |
| `200cddcb1abad216970c53fef3fb9253b9d8bab8` | 2024-08-10 | pipen/utils.py | fix: fix type checking in `utils.load_pipeline()` | tests/property/test_utils_properties.py::test_load_pipeline_pipen_instance_kwargs |
| `66d885a0339abcfa0158c72847d66b9370152065` | 2024-08-10 | pipen/utils.py | fix: fix `kwargs` not updated when pipeline is a `Pipen` object in `utils.load_pipeline()` | tests/property/test_utils_properties.py::test_load_pipeline_pipen_instance_kwargs |
| `8ce95bfe46ecc6af2ad23eaad97e49594c7e5707` | 2024-08-10 | pipen/pipen.py | style: fix type annotations in Pipen class | reason: typing/lint/style only - no runtime change |
| `e85f0cd4a24719a8b9f768e051bfab186fe85755` | 2024-08-10 | pipen/utils.py | fix: fix Pipen object not recognized by `utils.load_pipeline()` | tests/property/test_utils_properties.py::test_load_pipeline_pipen_instance_kwargs |
| `fad60be2527b9df6ab5fe13ed0df0771fd445077` | 2024-08-02 | - | docs: fix the decorations in the logs in README | reason: docs/CI workflow only - no runtime change |
| `055f76e261e280703830acc82afda636641da39e` | 2024-07-23 | - | docs: fix norm_outpath parameters in plugin.md | reason: docs/CI workflow only - no runtime change |
| `2fc21cf59203e0e044e2cb05735752fec3d64d47` | 2024-07-22 | pipen/pipen.py | enh: make better error message when set wrong type of starts for a pipeline | tests/property/test_pipen_proc_properties.py::test_set_starts_validation_and_nesting |
| `5c88717c33fae68b64456eb5d34f89128f1b6977` | 2024-07-20 | - | test: try fixing "previous item was not torn down properly" (pytest-dev/pytest-forked#67) | reason: tests only - no package runtime change |
| `fa84f65192896da1d96178aaf0333d649ddbf396` | 2024-07-20 | pipen/_job_caching.py | style: fix style issues | reason: typing/lint/style only - no runtime change |
| `388ca73480daca1c5edc71049123447699794069` | 2024-04-05 | pipen/progressbar.py | fix: fix error handling in ProcPBar class | reason: terminal progress-bar error handling requires live enlighten manager; no offline invariant |
| `7865f804832621d1a6156b9c282c50cbf47693b1` | 2024-03-15 | pipen/pipen.py | fix: fix all plugins being disabled by default | tests/property/test_pipen_proc_properties.py::test_pipen_setup_hook_runs_once_for_subclass_and_base |
| `0a46fb87d0001a13ced797bf64e1c749dcd959dc` | 2024-01-25 | pipen/_job_caching.py | fix: fix error when force-caching fails | reason: force-caching failure handling requires job caching lifecycle; not offline |
| `d9afc32936947fea932416409ef55c6dc0688cf0` | 2024-01-16 | pipen/utils.py | fix: update envs recursively for subclasses | tests/property/test_pipen_proc_properties.py::test_proc_subclass_option_inheritance |
| `be7eace0fe04af2ae779be85d87ef116f4d3e0a9` | 2023-10-20 | pipen/utils.py | 🔖 0.12.4 (#186) | tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec |
| `eace1356f1fe10edbc97c523b96d776f6c853d10` | 2023-10-19 | pipen/utils.py | 🔖 0.12.3 (#185) | tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec |
| `398b89652b429d00d69741d0e0fd5eda01f6f6f8` | 2023-10-19 | pipen/utils.py | 🔖 0.12.2 (#184) | tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec |
| `1fa2f1e367864638f19539894940ddafc3c4e3b1` | 2023-10-19 | pipen/utils.py | 🔖 0.12.1 (#183) | tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec |
| `52782c7b8af2381d45084ed514181cf450501960` | 2023-10-19 | pipen/utils.py | 🔖 0.12.0 (#182) | tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec |
| `8eaf66190cec51010880d5ae7c0efba7b915f272` | 2023-10-08 | pipen/channel.py | 🔖 0.11.1 (#181) | tests/property/test_channel_properties.py::test_expand_dir_preserves_columns_and_order |
| `a581093e33dc80bb3e2a07b44d065f493f65e883` | 2023-10-07 | pipen/channel.py |  🔖 0.11.0 (#180) | reason: pandas 2 migration and dependency bumps - no single runtime invariant |
| `6247c3c881b2217d3ced332b3ce2a0c5e20ec86c` | 2023-06-29 | pipen/proc.py | 🔖 0.10.6 (#179) | reason: pandas/numpy deprecation warning fix - no runtime behavior change |
| `f681babcd7a86c379e84bde75d1b4a98d5e9d97a` | 2023-06-26 | pipen/pipen.py | 🔖 0.10.5 (#178) | tests/property/test_pipen_proc_properties.py::test_set_starts_validation_and_nesting |
| `b54db5dd2a397518c21ee56ca7b0f9558ddd67af` | 2023-06-23 | pipen/version.py | 0.10.4 (#177) | reason: release/version bump only - no runtime change |
| `9b242393fec8ca30fafb763353430e03b625626c` | 2023-06-16 | pipen/version.py | 0.10.3 (#176) | reason: release/version bump only - no runtime change |
| `f9d9fb30b6806be5d4743f5b95dee100b5baa8e6` | 2023-06-09 | pipen/progressbar.py | 0.10.2 (#175) | reason: terminal progress-bar exception handling requires live enlighten manager; no offline invariant |
| `37a99cc92e83345e939fcff37a3d5e400b33dbc6` | 2023-06-09 | pipen/pluginmgr.py | 0.10.1 (#174) | reason: plugin hook addition (on_proc_script_computed) - no offline invariant |
| `4929be2b2e39511f27d6a58c4c585ff31b600dc8` | 2023-06-08 | pipen/pluginmgr.py | 0.10.0 (#173) | reason: plugin hook rename/addition for Proc initialization - no offline invariant |
| `962e1d1917c306cafa5387cfb67bc2205ed4006e` | 2023-06-06 | pipen/proc.py | 0.9.11 (#172) | tests/property/test_pipen_proc_properties.py::test_proc_subclass_option_inheritance |
| `42b52d8b02b7d5dd46014d3e73c88b4025047a66` | 2023-06-06 | pipen/utils.py | 0.9.10 (#171) | tests/property/test_utils_properties.py::test_mark_get_marked_meta_contract |
| `34deb54f390f622cd713131bd7677914f5095ada` | 2023-06-03 | pipen/procgroup.py | 0.9.9 (#170) | tests/property/test_utils_properties.py::test_mark_get_marked_meta_contract |
| `d358f42b68a66af29c1e01f4e96d9dd24eb0a8da` | 2023-05-12 | pipen/pluginmgr.py | 0.9.8 (#169) | reason: core plugin priority ordering requires plugin registry initialization; no offline invariant |
| `3d6012682e8d461b7a84d21850ef8faf1b817320` | 2023-05-01 | pipen/pipen.py | 0.9.7 (#168) | tests/property/test_utils_properties.py::test_desc_from_docstring_inheritance |
| `25c3075d13d40a7ca858043dbca0d76c03e79977` | 2023-04-17 | pipen/pipen.py | 0.9.6 (#167) | reason: plugin workdir creation, outdir suffix and log formatting only - no offline property invariant |
| `cfcf161fc1a26b8bce43befcfde315cc98bb4584` | 2023-04-16 | pipen/pipen.py | 0.9.5 (#166) | reason: workdir log formatting only - no runtime behavior invariant |
| `00a428335ad50a33f986266971a8169bc32b8220` | 2023-04-16 | pipen/pipen.py | 0.9.4 (#165) | reason: pipeline name fallback to class name depends on varname assignment context; not covered by property suite |
| `51769ec44218e58ad51a7854447df9d835ff096d` | 2023-04-14 | pipen/procgroup.py | 0.9.3 (#164) | tests/property/test_pipen_proc_properties.py::test_procgroup_add_proc_no_duplicate_starts |
| `9ca1c25f42ced3906dbb80d9f0a471c4fd011e5c` | 2023-04-13 | pipen/defaults.py | 0.9.2 (#163) | reason: terminal progress-bar rendering/update lifecycle requires a live enlighten terminal manager; no offline property invariant |
| `9a122a949db87fc5d92bff551bf7c7079adcd011` | 2023-04-13 | pipen/defaults.py | 0.9.1 (#162) | reason: Proc dependency/input ordering and runtime computation need multi-process pipeline execution; no offline property invariant |
| `df99f233e2ad9affbdb045910f73e3458c2d1e95` | 2023-04-13 | pipen/cli/version.py | 0.9.0 (#161) | reason: remote scheduler backend configuration requires scheduler/cloud runtime; no offline property invariant |
| `db91de3f1b5329f430a8a386160a887e27c76342` | 2023-04-11 | pipen/cli/version.py | 0.8.0 (#160) | tests/property/test_pipen_proc_properties.py::test_proc_name_resolution |
| `d101acf518208ad36fd94744641489010b040641` | 2023-04-09 | pipen/cli/profile.py | 0.7.3 (#159) | reason: CLI profile listing and plugin hooks - CLI/hook wiring, no offline invariant |
| `3a632edd468e4cb4a94f91f7a53d680cb9289c33` | 2023-03-30 | pipen/utils.py | 0.7.2 (#158) | tests/property/test_utils_properties.py::test_mark_get_marked_meta_contract |
| `e2395b351d2a28e7f838f5ab48cd0a43fa301b08` | 2023-03-29 | pipen/version.py | 0.7.1 (#157) | reason: release/version bump only - no runtime change |
| `1ab9fc39a67a910d4ff0b46e9500718849aef765` | 2023-03-29 | pipen/proc.py | 0.7.0 (#156) | tests/property/test_utils_properties.py::test_mark_get_marked_meta_contract |
| `1c4724f0a6436f57887bdb78e0913933fc21778e` | 2023-03-20 | pipen/pipen.py | 0.6.4 (#155) | tests/property/test_utils_properties.py::test_desc_from_docstring_inheritance |
| `09fb520867960d14d2ab680e1afc1e8f10541808` | 2023-03-15 | pipen/defaults.py | 0.6.3 (#154) | reason: log trailing-space trimming formatting only - no runtime change |
| `51eb15d983915716ddf85699f5afa13b001e55cd` | 2023-03-13 | pipen/job.py | 0.6.2 (#153) | reason: xqute adoption and progress-bar display changes - dependency/terminal behavior |
| `b31df6b2f1eaf01a3336b10c4e1370a2d5840f0f` | 2023-03-10 | pipen/defaults.py | 0.6.1 (#152) | reason: user config path expansion (~/.pipen.toml) depends on user home config environment; no offline deterministic invariant |
| `972d0ac7387cb6e400daa87ac0035cd76818f233` | 2023-03-10 | examples/caching.py | ✨ Allow subclassing Pipen to create a pipeline (#151) | tests/property/test_pipen_proc_properties.py::test_pipen_setup_hook_runs_once_for_subclass_and_base |
| `4e6219f69bae058d2d5d234867fac3c14d74632d` | 2023-03-07 | pipen/channel.py | 0.5.2 (#150) | tests/property/test_pipen_proc_properties.py::test_procgroup_add_proc_no_duplicate_starts |
| `e4260258df986c925dddff1d49a3d252969cab63` | 2023-03-03 | pipen/utils.py | 0.5.1 (#149) | reason: remove remaining more-itertools dependency - no runtime behavior change |
| `6c7520b60dc30f0f1a7c287dc7da1621e6733e3d` | 2023-03-03 | pipen/__init__.py | 0.5.0 (#148) | tests/property/test_pipen_proc_properties.py::test_procgroup_add_proc_no_duplicate_starts |
| `060aab617835d7ba8d3991c1f232f6e0d62b779e` | 2023-02-26 | pipen/cli/plugins.py | 0.4.6 (#147) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `0d2dfefde9bd058d0132dca00dbf7a96500f7328` | 2023-02-26 | pipen/utils.py | 0.4.5 (#146) | reason: banner alignment formatting only - no runtime change |
| `750e704fdb3f20aca2bdf2194f99f0a630b50db5` | 2023-02-24 | pipen/cli/_main.py | 0.4.4 (#145) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `15b2e01ad7405b8d71208d0d490535f3a223a18d` | 2023-02-24 | pipen/cli/_hooks.py | 0.4.3 (#144) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `ce657421b72b4a68895cfa70881589a6a41d9ddc` | 2023-02-22 | pipen/version.py | 0.4.2 (#143) | reason: release/version bump only - no runtime change |
| `933ad794ad4611436a72ce4f18fbba00344ccd2d` | 2023-02-20 | pipen/cli/_main.py | 0.4.1 (#142) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `b5ed061b921a4bdf72d8e237c5d15056a15bf639` | 2023-02-20 | pipen/__main__.py | 0.4.0 (#141) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `96c7b28e58530242276ffe9aa191f95f48de7502` | 2023-02-01 | pipen/version.py | 0.3.12 (#140) | reason: release/version bump only - no runtime change |
| `96b2c23f7f4de0fc76048a235ae8fcdaa13f3b84` | 2023-01-31 | pipen/proc.py | 0.3.11 (#139) | reason: pandas channel warning suppression - no runtime behavior change |
| `7a7b980829497a58c4b0a326ad33b3a453d754be` | 2023-01-24 | - | 📝 Fix github workflow badges in README | reason: docs/CI workflow only - no runtime change |
| `0d1f1dd6de38fdf75f38a490c247a85d2ec8f0cf` | 2023-01-24 | pipen/cli/version.py | 0.3.10 (#138) | reason: Proc dependency/input ordering and runtime computation need multi-process pipeline execution; no offline property invariant |
| `8cf946213043168468ab23233d1eb041db382cd6` | 2022-12-09 | pipen/version.py | 0.3.9 (#137) | reason: release/version bump only - no runtime change |
| `1a500384d6ad14636256fda700cd859d684b914e` | 2022-12-05 | pipen/pluginmgr.py | 0.3.8 (#136) | reason: plugin hook registry/polling wiring requires live job/pipeline execution; no offline property invariant |
| `41d6303b8d5b391d303396a1202a2940227aef89` | 2022-09-28 | pipen/version.py | 0.3.7 (#135) | reason: release/version bump only - no runtime change |
| `eb8d26234db0727175300eebe78ddd27222ab2dd` | 2022-09-22 | pipen/pipen.py | 0.3.6 (#134) | reason: Pipen lifecycle/config/logging behavior is outside the tested invariants; no offline property invariant |
| `553b0998a72c32cd19e403f4369ff13f6a221c69` | 2022-05-22 | pipen/proc.py | 0.3.5 (#133) | tests/property/test_pipen_proc_properties.py::test_proc_subclass_option_inheritance |
| `e23c4d43df7f355333a782bafb8b339b6ed38398` | 2022-05-17 | pipen/cli/plugins.py | 0.3.4 (#132) | reason: terminal log width and CLI version display - formatting/CLI only |
| `ffbc155b4db010a0a7ba9f9b16a382c451dd1837` | 2022-05-16 | pipen/__init__.py | 0.3.3 (#131) | reason: default log width and panel formatting - log formatting only |
| `1bbb52a2657b22cd53b432c55b9f07a799785a99` | 2022-05-12 | - | 0.3.2 (#130) | reason: CI workflow/CHANGELOG/lockfile metadata only - no runtime change |
| `1d0ed6105ec35123d09a21bdff14addaca2a5167` | 2022-05-12 | pipen/version.py | 0.3.2 (#129) | reason: release/version bump only - no runtime change |
| `927b8a373a8b48efc628a3bde1c72fd9b32225d5` | 2022-05-12 | pipen/pipen.py | 0.3.1 (#128) | reason: pipeline info log hides config metadata - log formatting only |
| `898ca7dac7c61d2e477e4100d8fe0b5c1f650849` | 2022-05-11 | pipen/_job_caching.py | 0.3.0 (#127) | reason: rtoml signature serialization and dependency upgrade - caching workflow not covered |
| `2d32105511222cff2287e985708e80eba56276c7` | 2022-05-04 | pipen/pipen.py | 0.2.16 (#126) | tests/property/test_utils_properties.py::test_load_pipeline_pipen_instance_kwargs |
| `03027be87c8a736552fca698b96264ac8b3f7c9f` | 2022-04-04 | pipen/proc.py | 🔖 0.2.15 (#125) | reason: pandas FutureWarning and Proc.from_proc docstring only - no runtime invariant |
| `d9d95288bc895ccf3b492c591c9aca8189c67f4a` | 2022-01-07 | pipen/job.py | 🔖 0.2.14 (#124) | reason: cached-job queue ordering and log shortening require job queue execution; no offline invariant |
| `565a323e501c6165fc72f315a2e202f628d668cc` | 2021-12-13 | pipen/_job_caching.py | 🔖 0.2.13 (#122) | reason: force-cache without signature requires job caching lifecycle; no offline invariant |
| `85730ffc287b1a9b5ef2b0cab933e963580d29ee` | 2021-12-07 | pipen/proc.py | 0.2.12 (#121) | reason: typo fix only - no runtime behavior change |
| `6e0403cc2eeab1e55bd2e0e364072ddb79d84c6d` | 2021-12-06 | pipen/proc.py | 0.2.11 (#120) | tests/property/test_pipen_proc_properties.py::test_proc_subclass_option_inheritance |
| `3f7c633c154c67945314c54d9dca1284ed60422c` | 2021-12-06 | pipen/pluginmgr.py | 0.2.10 (#119) | reason: plugin hook addition and default docstring text - no offline property invariant |
| `33e1d138f20f6dd376c1a1589311c36466d971d4` | 2021-12-06 | pipen/proc.py | 0.2.9 (#118) | reason: requires assignment via metaclass dependency graph construction - no offline property invariant |
| `9cea5e5bb8663a945eda1ecd6ade63e9b8a4aa21` | 2021-12-01 | pipen/proc.py | 0.2.8 (#117) | reason: dependency channel forward-fill requires multi-process input computation; no offline invariant |
| `884f595dafebea1ac63bba2fd32c7b78d4a8ee3f` | 2021-11-15 | pipen/proc.py | 0.2.7 (#116) | tests/property/test_pipen_proc_properties.py::test_proc_subclass_option_inheritance |
| `d3eb2e0c1114df5759090f3e704c32851113a53c` | 2021-10-31 | - | ✏️ Fix plugin links in README.md | reason: docs/CI workflow only - no runtime change |
| `dfb1b04cfc3f49e7408243baf9d0eed719312a63` | 2021-10-31 | pipen/proc.py | 0.2.5 (#115) | reason: Proc relative script path/docstring inheritance and dependency column order require Proc runtime initialization; no offline invariant |
| `2654c73cbb9a0b1184d3431b2fa641aa19dd751c` | 2021-10-29 | pipen/defaults.py | 0.2.4 (#114) | reason: terminal progress-bar rendering/update lifecycle requires a live enlighten terminal manager; no offline property invariant |
| `774487f9196571ef4630179683ad0cd1374ece3c` | 2021-10-20 | examples/input_data_callback.py | 0.2.3 (#112) | reason: example/tutorial script only - not library runtime |
| `d4a1ded08f392a23a44c51962f0b1d13badcdd26` | 2021-10-11 | pipen/cli/_main.py | 0.2.2 (#111) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `41611d21310ffa1cc731bb129e76c53648c26f2c` | 2021-10-08 | pipen/cli/_main.py | 0.2.1 (#110) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `6e680a84aa39a71e0501cd5c7c87c8739214ec62` | 2021-10-08 | pipen/cli/__init__.py | 0.2.0 (#109) | reason: historical release/refactor bundling multiple changes without a single offline property invariant |
| `aa6025d05750248e493dbbb0a2063482c71d1689` | 2021-10-04 | pipen/pipen.py | 0.1.4 (#108) | reason: plugin hook lifecycle and cached-job log brackets require pipeline execution; no offline invariant |
| `8027fb9e18532012d3e68d0c67e44643ef6d9ea7` | 2021-10-03 | pipen/job.py | 0.1.3 (#107) | reason: Proc.args to envs API rename and on_proc_init hook - no offline invariant |
| `60399da891abbbbe1d3a8d2469e675ebd5cb1c31` | 2021-10-02 | pipen/exceptions.py | 0.1.2 (#106) | tests/property/test_pipen_proc_properties.py::test_set_data_wraps_str_and_bytes |
| `b8f59915f9c085b020d7bbea9f8804cf2a0780c8` | 2021-09-24 | examples/plugin-example.py | 0.1.1 (#105) | tests/property/test_pipen_proc_properties.py::test_pipen_setup_hook_runs_once_for_subclass_and_base |
| `ae023fded94745cebc744d37749d38508ae54592` | 2021-09-13 | - | Fix docs building | reason: docs/CI workflow only - no runtime change |
| `ee91fcf9337646084c41c1a460754bfb5d1f10e3` | 2021-09-13 | pipen/job.py | Fix a proc naming issue | tests/property/test_pipen_proc_properties.py::test_proc_name_resolution |
| `3f1ec4fb465d95bada571c7d1e0a2928d2a07291` | 2021-09-12 | pipen/cli/profile.py | Fix mypy check | reason: typing/lint/style only - no runtime change |
| `c523828e96493e48e8aa8fdbded3b880f047756f` | 2021-08-30 | pipen/__init__.py | 0.0.4: Fix liqiuidpy version to 0.6.* | reason: dependency pin (liquidpy) only - no runtime change |
| `6cab935a4dee578566470760444e4b117abb27f9` | 2021-08-23 | pipen/pipen.py | Fix process running order | reason: process running order requires multi-process pipeline execution; no offline invariant |
| `3674cac119e981bde5c2f7f7e95fb5a168c489f4` | 2021-05-18 | pipen/_job_caching.py | 0.0.3 (#102) | reason: early 0.0.3 release bundling caching/proc singleton/channel features; no single current invariant |
| `7aa0fde0bdcc70545df91c0af218087e22cb721a` | 2021-05-18 | pipen/channel.py | Fix linting | reason: typing/lint/style only - no runtime change |
| `d1a526843d740f4e92babf489464ff5e9250c454` | 2021-01-01 | pipen/_proc_properties.py | Fix files for input when it is a dataframe | reason: job input files from a DataFrame require job preparation/execution; no offline invariant |
| `66f4ef3e8078971092463579b3d0fb8c945702e0` | 2020-12-10 | pipen/_job_caching.py | FIx job not cached if input is missing. Don't redirect output only if absolute path specified | reason: job caching with missing input/absolute output paths requires job cache workflow; no offline invariant |
| `b8ac10fe6e86057be4df37d432f83313ec4c22cb` | 2020-12-06 | pipen/_job_caching.py | Fix caching issue; Add singleton to proc to force singleton. | reason: Proc singleton and caching behavior require runtime Proc lifecycle; not covered by property suite |
| `a1a6229fecdd729d5580bfa91bfd606512887d99` | 2020-12-05 | example/example.py | Pump to 0.0.2 (#101) | reason: 0.0.2 release bundling hooks/plugin options/channel features; no single current invariant |
| `f5d8c3391f96230a55680637b10d56be6ee7195b` | 2020-11-04 | - | Update requirements for docs. (#100) | reason: docs/CI workflow only - no runtime change |
| `dbe8e036c2ca07824c5ec49817e1c6b1ac6fc283` | 2020-08-14 | - | Fix tests according to python-varname v0.4.0 | reason: tests only - no package runtime change |
| `e1662a5dd9b8ae7c69ba137e92d7dca9630c8694` | 2020-05-28 | pyppl/__init__.py | Bump to 3.2.1 (#97) | reason: legacy pyppl module removed from repository - no current runtime code |
| `55af22eaf1328841407b54fe57a4e7189e3f26a9` | 2020-05-27 | pyppl/_job.py | Fix job input loses key of empty list | reason: legacy pyppl module removed from repository - no current runtime code |
| `9004fbcabda02f955ffddafd3ae27964402c97c8` | 2020-05-19 | pyppl/pyppl.py | Fix tag set in runtime not updated to proc in log | reason: legacy pyppl module removed from repository - no current runtime code |
| `98f341166a89d225efa1798f75797d97f6b21419` | 2020-05-19 | pyppl/pyppl.py | Fix styling | reason: legacy pyppl module removed from repository - no current runtime code |
| `e63937e711bb980ee9f35a47d3ff204c168c4e4a` | 2020-05-11 | pyppl/_proc.py | Fix style | reason: legacy pyppl module removed from repository - no current runtime code |
| `2b4dec6080d65d8d48297e44d93f1fe146d09a1f` | 2020-05-11 | examples/switchRunnerProfile/switchRunnerProfile.py | Fix examples | reason: example/tutorial script only - not library runtime |
| `60d41019f660182d88ed3ebbe02aa26417f555fd` | 2020-05-11 | pyppl/logger.py | Fix logger_init API runs after init_levels for logger. | reason: legacy pyppl module removed from repository - no current runtime code |
| `0b8b7612b10ff19f6933e82a56151e4fb95491e7` | 2020-05-10 | pyppl/__init__.py | pump to 3.1.1 (#95) | reason: legacy pyppl module removed from repository - no current runtime code |
| `2c8bf1147157291d8f8b37ca0db8fc493db95b5f` | 2020-04-22 | pyppl/__init__.py | Pump to 3.1.0 (#94) | reason: legacy pyppl module removed from repository - no current runtime code |
| `be779b758924182491d3ebed44c7a8b243139217` | 2020-01-22 | pyppl/__init__.py | Pump to v3.0.3 (#93) | reason: legacy pyppl module removed from repository - no current runtime code |
| `90aa2daa05682533a463c100038deee0bfc24bef` | 2020-01-15 | pyppl/_fsutil.py | pump to v3.0.2 (#92) | reason: legacy pyppl module removed from repository - no current runtime code |
| `9e2f955d4ed4ae0b8b59ed5604ca9ac622b849e8` | 2019-12-31 | examples/checkDone/checkdone.py | pump to 3.0.1 (#91) | reason: legacy pyppl module removed from repository - no current runtime code |
| `d4608ad455200ffac4194330e6bafa7ae35b065b` | 2019-12-27 | pyppl/utils.py | Fix utils.try_deepcopy. | reason: legacy pyppl module removed from repository - no current runtime code |
| `cddbfdd4ee932b76b8bcc8c18bc73def6d34a68c` | 2019-12-27 | pyppl/__init__.py | Fix PluginConfig not use existing value when adding a config | reason: legacy pyppl module removed from repository - no current runtime code |
| `adf719f4d1ca5e8f9baa4171841b262e86277461` | 2019-12-25 | api.py | prepare 3.0 (#89) | reason: legacy pyppl module removed from repository - no current runtime code |
| `a2f08856c0df2ba8a109fbaae80bf8e7b091d287` | 2019-12-10 | pyppl/job.py | Fix processes not cached using symbolic links to input file as output | reason: legacy pyppl module removed from repository - no current runtime code |
| `8f74b72fa044f78aad6e4fe84d31ce935d9cf43a` | 2019-12-06 | api.py | Add requirements.txt to trigger github "Used by" (#87) | reason: legacy pyppl module removed from repository - no current runtime code |
| `cca9674258dfda03ba23d0d8fb7f9faf088e5962` | 2019-12-05 | - | Fix runner tests | reason: tests/docs only - no runtime change |
| `baddbf8095cbc1bf6652326ed4a6d9b39e760b1c` | 2019-12-04 | pyppl/proc.py | Fix proc.envs.xxx not loaded while running. | reason: legacy pyppl module removed from repository - no current runtime code |
| `92a1549627cbd91c5dd5e5c273e81dc8ffa896f9` | 2019-11-29 | pyppl/__init__.py | pump to v2.3.1 (#86) | reason: legacy pyppl module removed from repository - no current runtime code |
| `ba12e3c5d7f5f55cc64d7254ec4ca828a4927f38` | 2019-11-22 | pyppl/channel.py | Fix styles | reason: legacy pyppl module removed from repository - no current runtime code |
| `8790cfaf6afe0cafc66727f97bde2ce474e27d18` | 2019-11-22 | pyppl/__init__.py | Fix styles | reason: legacy pyppl module removed from repository - no current runtime code |
| `c623cd01949dfb5d5674aa72eb0fa1b2eab35712` | 2019-11-22 | pyppl/proc.py | Fix kwargs for Proc construct not using __setattr__ | reason: legacy pyppl module removed from repository - no current runtime code |
| `fb67159f89c29fb7f2a059bf9cbefa37ca869278` | 2019-11-19 | pyppl/proc.py | Fix utils.config.args been overwritten | reason: legacy pyppl module removed from repository - no current runtime code |
| `4113aa366b3a022a289c8c821f7aad606d4ec206` | 2019-11-18 | api.py | pump to 2.3.0 (#85) | reason: legacy pyppl module removed from repository - no current runtime code |
| `b3f3928d02c42479622316957b75d80dd397b7e1` | 2019-11-18 | examples/demo/TCGAprocs.py | Fix examples according to v2.3.0 | reason: example/tutorial script only - not library runtime |
| `d2eca8b840cc4b05170c7741b62f63ce586c189f` | 2019-11-14 | pyppl/procset.py | Fix a bug that procset module function with restore does not take effect. | reason: legacy pyppl module removed from repository - no current runtime code |
| `437865a3150767a3fa5b5bfb1a059e6c77e3e8d3` | 2019-10-23 | pyppl/__init__.py | Pump to 2.2.0 (#84) | reason: legacy pyppl module removed from repository - no current runtime code |
| `3e44a121b759cd8556df0aa158418add2c29430e` | 2019-10-23 | pyppl/job.py | Fix job not submitting while retrying. | reason: legacy pyppl module removed from repository - no current runtime code |
| `d19bd6c663a9d3610948011a561b5211f107393e` | 2019-10-16 | pyppl/__init__.py | Add CLI hooks for plugins (#83) | reason: legacy pyppl module removed from repository - no current runtime code |
| `e0737be1eb17c478d50e667084deea97ad750e9e` | 2019-10-15 | pyppl/job.py | Forcecache (#82) | reason: legacy pyppl module removed from repository - no current runtime code |
| `3d936ded0818179578ce8459352cf8edc6227f0d` | 2019-10-11 | pyppl/console.py | Fix code styles | reason: legacy pyppl module removed from repository - no current runtime code |
| `7d2c993a3b22c25116a16c46c6975d9bc4bea0ed` | 2019-10-11 | - | Fix more tests | reason: tests only - no package runtime change |
| `5d5bc73a6897f60c4a9eb6a03ac109685e89cb31` | 2019-10-11 | - | Fix tests for added trap command. | reason: tests only - no package runtime change |
| `622c2e37c17456990b47ce35b0bb32f53c7d631c` | 2019-10-11 | pyppl/job.py | Fix if some SGE fails to generate stdout/err file. | reason: legacy pyppl module removed from repository - no current runtime code |
| `c378d9667af2d14201a5c8b9f10c24ce60e060e8` | 2019-10-09 | pyppl/proc.py | Fix error when some objects cannot be deeply copied while coping a process; fix error while @ in job names for sge runner. | reason: legacy pyppl module removed from repository - no current runtime code |
| `8f6527dfb2b849363625108a0b19c8e3bb45fb7e` | 2019-09-30 | pyppl/console.py | Fix pyppl cli -before validation. | reason: legacy pyppl module removed from repository - no current runtime code |
| `588fc00b6928a52f9f4cbf6c3d78780803d5ea52` | 2019-08-21 | pyppl/__init__.py | pump to 2.1.3 (#75) | reason: legacy pyppl module removed from repository - no current runtime code |
| `1a521357b923bce0b24c1e83968dfc580a8caf27` | 2019-08-19 | pyppl/__init__.py | pump to 2.1.2 (#74) | reason: legacy pyppl module removed from repository - no current runtime code |
| `e17ab69c3657f818afc1e1a3441b14d288b463f1` | 2019-08-19 | - | Fix tests and coverage | reason: tests only - no package runtime change |
| `9b47d715d40244aac6e568e5444f7df7927ee97b` | 2019-08-08 | pyppl/__init__.py | pump to 2.1.1 (#73) | reason: legacy pyppl module removed from repository - no current runtime code |
| `b79b6ddff55cef5b75ab98424e998fb214224926` | 2019-08-05 | api.py | pump to 2.1.0 (#71) | reason: legacy pyppl module removed from repository - no current runtime code |
| `3d0fe6c8d620511e735cdbeaeba374fffaa8a519` | 2019-08-05 | pyppl/__init__.py | Finish tests for plugin system #69 | reason: legacy pyppl module removed from repository - no current runtime code |
| `bac1e778f5ceea7b9359b405febb28127790e6e0` | 2019-08-01 | pyppl/plugin.py | Fix when no data passed | reason: legacy pyppl module removed from repository - no current runtime code |
| `79fa8e42a141d6452fb72277d63a866b57a32abf` | 2019-07-17 | pyppl/job.py | Fix if resetting output directory fails | reason: legacy pyppl module removed from repository - no current runtime code |
| `98676a750dcafe70f56baf0cccd288e2e269da91` | 2019-07-12 | pyppl/__init__.py | Add plugin system #69 | reason: legacy pyppl module removed from repository - no current runtime code |
| `272355a4768df511b0b082431d8bc736aee62ac0` | 2019-07-12 | pyppl/__init__.py | Implement #66 | reason: legacy pyppl module removed from repository - no current runtime code |
| `67625fa0e56965dadc595ccd35d3e217c05ff7a3` | 2019-07-10 | pyppl/job.py | Fix #65 | reason: legacy pyppl module removed from repository - no current runtime code |
| `162bf67c88903a1b512d06aba7257d711927f99e` | 2019-07-08 | - | Fix demo video link in README (#64) | reason: docs/CI workflow only - no runtime change |
| `dac847bb8f1f4b70ea68608bc1daa251cb14f540` | 2019-07-08 | - | Fix demo video link. | reason: docs/CI workflow only - no runtime change |
| `bbf3f105dd974a7a35f95486f33554595520e285` | 2019-06-28 | - | 2.0.0 (#62) (#63) | reason: release metadata only - no code or test files changed |
| `7c8b82464fbf45c98f5ca205363f2dfe48ceb4b0` | 2019-06-28 | api.py | 2.0.0 (#62) | reason: legacy pyppl module removed from repository - no current runtime code |
| `64eac100087064c55c53afc80bc72247b338f7a4` | 2019-06-28 | pyppl/console.py | Fix code quality issues. | reason: legacy pyppl module removed from repository - no current runtime code |
| `3ba51a89091d23e77fd12904782985e77e141ced` | 2019-06-26 | pyppl/job.py | Fix current config not loaded while run a process | reason: legacy pyppl module removed from repository - no current runtime code |
| `aebd2c2ab28a0a173ccd4413a8fdef4d55c9d5eb` | 2019-06-25 | pyppl/job.py | Fix profile cannot be set by proc.runner. | reason: legacy pyppl module removed from repository - no current runtime code |
| `44454830b80a27aeb93596501e6412b7b4b7f97d` | 2019-06-25 | pyppl/job.py | Fix job script always updates. | reason: legacy pyppl module removed from repository - no current runtime code |
| `698056ea4307c1ad3d401f5adf2c59896c98086b` | 2019-06-21 | examples/100jobs/100jobs.py | Adopt more of 3rd-party packages. (#49) | reason: legacy pyppl module removed from repository - no current runtime code |
| `821cc4bcfb369bbd6c3692b4756f572ad3087c82` | 2019-03-20 | pyppl/utils/__init__.py | Fix empty path showing as . in log. | reason: legacy pyppl module removed from repository - no current runtime code |
| `5feff47a52a7bb32b7130daaaff598cbb3a9656f` | 2019-03-06 | pyppl/utils/cmd.py | Fix status checking for "bin/pyppl status"; Support specify the stream name to save for utils.cmd.Cmd.readline. | reason: legacy pyppl module removed from repository - no current runtime code |
| `3a3339874a9968334b9627f8fbdf62dc92816d3e` | 2019-02-27 | - | Fix template test; add status subcommand for bin/pyppl to check the status of a process. | reason: docs/tests/CI metadata only - no runtime change |
| `bbecd3e036cd4313b0c8bc8625b33871442e8992` | 2019-02-26 | pyppl/job.py | Fix template function R converting dict to R list with irregular keys. | reason: legacy pyppl module removed from repository - no current runtime code |
| `9baa87fac47a22edb67d162a37d4adddc6517837` | 2019-02-21 | pyppl/parameters.py | Fix required options without descriptions not showing in help page for parameters. | reason: legacy pyppl module removed from repository - no current runtime code |
| `40234ca4624bf9399f20f6cb5122f504bd577a62` | 2019-02-20 | pyppl/__init__.py | Fix #48 | reason: legacy pyppl module removed from repository - no current runtime code |
| `6a01ba4f16a27fcbf3f57fd4f21436e71b9e5bc9` | 2019-02-11 | pyppl/utils/cmd.py | Fix utils.cmd | reason: legacy pyppl module removed from repository - no current runtime code |
| `eb597ccbee6678cdbe9ecc188cd64a9d75e18211` | 2019-02-04 | - | Fix logger test. | reason: tests only - no package runtime change |
| `7f15a5afe8ddba46bf75bd807266eccbd75cce7d` | 2019-01-28 | pyppl/logger.py | Fix logger formatted conflicts. | reason: legacy pyppl module removed from repository - no current runtime code |
| `b1b21d3abfe6ea9716c4bbd265e928197d62e32f` | 2019-01-28 | pyppl/template.py | Fix _TemplateFilter.filename bug. | reason: legacy pyppl module removed from repository - no current runtime code |
| `5b5fdf0e8aa1e2b9f867e7187355cf59521da1b9` | 2019-01-28 | pyppl/template.py | Fix _TemplateFilter.filename bug. | reason: legacy pyppl module removed from repository - no current runtime code |
| `efddf224ed5f7bfb837986f935f3b46c8353a73b` | 2019-01-23 | - | Fix a bug in bin/pyppl | reason: legacy pyppl CLI script only - removed from current runtime |
| `5307c9d1eff7dcb7e81afd1d2b773d2594524ed0` | 2019-01-09 | pyppl/parameters.py | Fix parameter callback issue | reason: legacy pyppl module removed from repository - no current runtime code |
| `8c08acf97fc5c334c4a29c41b842d565b1a8728e` | 2018-12-20 | api.py | Mergsub (#47) | reason: legacy pyppl module removed from repository - no current runtime code |
| `3e995cc1c5bd11d7fd9fc0a7bed0254e46ff0383` | 2018-12-13 | pyppl/job.py | Fix retry problems | reason: legacy pyppl module removed from repository - no current runtime code |
| `0bc67deeed08a3be1b7bdbd9d0ef30392609a684` | 2018-11-27 | pyppl/job.py | Fix a bug that rcfile's been purged. | reason: legacy pyppl module removed from repository - no current runtime code |
| `89956f9c9da93568f90bab44f22d58afea8473b1` | 2018-11-06 | pyppl/jobmgr.py | Fix 1-sec waiting for cached procs. | reason: legacy pyppl module removed from repository - no current runtime code |
| `9b1239941cca5590fce4200bcb90418e8b3c68b9` | 2018-11-05 | pyppl/job.py | Fix retrying beyond errntry. | reason: legacy pyppl module removed from repository - no current runtime code |
| `b73e9561c5fac30fce105df1d28929d1ae35bc34` | 2018-11-02 | pyppl/aggr.py | Fix linting issues. | reason: legacy pyppl module removed from repository - no current runtime code |
| `cf4bba47278cbfaccc0d7e4029fcad0273ac2491` | 2018-10-26 | pyppl/__init__.py | Optq (#45) | reason: legacy pyppl module removed from repository - no current runtime code |
| `92cabd96f03525a11bc0ef49d8a427ce0d6a6172` | 2018-10-01 | pyppl/template.py | Fix template filter R | reason: legacy pyppl module removed from repository - no current runtime code |
| `d28010d1899b474563f7244b52a6654c8d542dfa` | 2018-09-24 | pyppl/parameters.py | Allow parameter overwritten by py type; Fix liquid Exceptions in utils.parallel. | reason: legacy pyppl module removed from repository - no current runtime code |
| `73a3c6b28215b006076bfd2630bb7c7ddc31dc72` | 2018-09-19 | api.py | Liquid (#44) | reason: legacy pyppl module removed from repository - no current runtime code |
| `534a8187197169fcd5d21f41cfdb6b09993915c5` | 2018-09-10 | pyppl/__init__.py | Fix tests. | reason: legacy pyppl module removed from repository - no current runtime code |
| `65ec188422cc5c567d3337085afae49e4a05dcdc` | 2018-09-05 | - | Fix docs | reason: docs/CI workflow only - no runtime change |
| `9b0ebacc659ef55db4739ba27ca15fafde407f17` | 2018-09-05 | - | Rmsvg (#42) | reason: docs/CI workflow only - no runtime change |
| `26aecef0af7ad7c051ea2e53f97e650a250ba9b8` | 2018-09-05 | pyppl/parameters.py | Fix codacy issues | reason: legacy pyppl module removed from repository - no current runtime code |
| `b891526efab928094c2c8dfccfa4bae4543a9d12` | 2018-09-05 | pyppl/parameters.py | Fix parameters tests | reason: legacy pyppl module removed from repository - no current runtime code |
| `e538b9cf37c41baf2699ccc0583c08b85720a014` | 2018-08-28 | pyppl/runners/runner_ssh.py | Fix ssh runner issue. | reason: legacy pyppl module removed from repository - no current runtime code |
| `ed1fd245da212525053ba277fb0f06b541696406` | 2018-08-14 | pyppl/__init__.py | Fix a builtin template issue | reason: legacy pyppl module removed from repository - no current runtime code |
| `e860a4a0e133df04359ea7b586e3ed267fd26c8b` | 2018-08-08 | pyppl/runners/runner_ssh.py | Fix issue on OSX | reason: legacy pyppl module removed from repository - no current runtime code |
| `962ec97a6fd9b23eeb87929ded6c3bf0900f46d8` | 2018-08-08 | pyppl/job.py | Fix according to codacy reports | reason: legacy pyppl module removed from repository - no current runtime code |
| `da8c9f8efc1cf3dc6f23c4dad86cdc3365085305` | 2018-08-08 | pyppl/parameters.py | Testfi (#38) | reason: legacy pyppl module removed from repository - no current runtime code |
| `8a216a87f075f472c96d0c3a5dd309452be0ed16` | 2018-08-02 | pyppl/utils/cmd.py | Fix ResourceWarning for python2 | reason: legacy pyppl module removed from repository - no current runtime code |
| `147f00061638d54bf6355a44f4d4468d72e9bc25` | 2018-08-02 | pyppl/runners/helpers.py | Fix runner tests. | reason: legacy pyppl module removed from repository - no current runtime code |
| `b18caf73c52282d23acf2a1d648e750b6da8f8b1` | 2018-08-01 | pyppl/__init__.py | Fix halt/ctrl-c handling. | reason: legacy pyppl module removed from repository - no current runtime code |
| `ecbe14ee1b0bac421fd0977cc3bc0d10c1a8308b` | 2018-07-31 | pyppl/__init__.py | Implements #33 | reason: legacy pyppl module removed from repository - no current runtime code |
| `d13b0be984b57580b780a930b4fde4ca34d8daeb` | 2018-07-30 | pyppl/aggr.py | Fix aggr module on function | reason: legacy pyppl module removed from repository - no current runtime code |
| `6f8ed59115d38e3d07a9d0dbb849da6e05c4cc9a` | 2018-07-25 | pyppl/aggr.py | Fix aggr delegation issues. | reason: legacy pyppl module removed from repository - no current runtime code |
| `fd9b04bb31aedccb8a1737f41d194a69cd5c8794` | 2018-07-19 | pyppl/parameters.py | Fix a bug for parameters to always show help page when empty string passed. | reason: legacy pyppl module removed from repository - no current runtime code |
| `f31a09aae1457da4fe2cb54465036166a81d510c` | 2018-07-18 | - | Fix testPyPPL according to aggr change. | reason: tests only - no package runtime change |
| `2ced65e73477b894ba9fa68aeac6955925a5ad4d` | 2018-07-09 | - | Add codacy-coverage in .travis.yml; close #32 | reason: tests only - no package runtime change |
| `883ceb27cb17e6ef3ec427c57c3830258004c618` | 2018-07-09 | pyppl/__init__.py | Fix coverage in travis.yml | reason: legacy pyppl module removed from repository - no current runtime code |
| `865adade7f1be720f2fb7877e249beeaa05f898c` | 2018-07-09 | pyppl/__init__.py | Misc fixes | reason: legacy pyppl module removed from repository - no current runtime code |
| `209bddbf72a911fb2ff931539f2f544c83c80289` | 2018-07-09 | - | Fix mocks for python3.6 | reason: tests only - no package runtime change |
| `bc02f7b66bf14a6f172f6c2171bbb3ffee1d168a` | 2018-07-09 | pyppl/utils.py | Fix testWatchPool in testJobmgr.py | reason: legacy pyppl module removed from repository - no current runtime code |
| `6e0df955d72ddfe20b6c3e92a1059efc5ff07537` | 2018-07-09 | - | Fix testWatchPool in testJobmgr.py | reason: tests only - no package runtime change |
| `0dffd406c30cfc1e39aa52ea63a8d6fa2685cf2a` | 2018-07-09 | - | Fix testWatchPool in testJobmgr.py | reason: tests only - no package runtime change |
| `fca144e7f6f02168cd8797e8fa991a22cfbd4a86` | 2018-07-09 | - | Fix testWatchPool in testJobmgr.py | reason: tests only - no package runtime change |
| `6b59159d3c40a968f030d734b4c86dd34d84b8cf` | 2018-07-09 | - | Fix testWatchPool in testJobmgr.py | reason: tests only - no package runtime change |
| `0004f0698cc307f4d9d32397884b06f77eaa9689` | 2018-07-09 | - | Fix a bug in TestRunnerSlurm | reason: tests only - no package runtime change |
| `4b6fca843ed83a00e95932bd7e1903ca4e330e1a` | 2018-07-09 | - | Fix .travis.yml | reason: tests only - no package runtime change |
| `571bebd5179513ed47b19204d6b64653e17df86a` | 2018-07-09 | pyppl/__init__.py | Try to do #32 | reason: legacy pyppl module removed from repository - no current runtime code |
| `7931a225c875760e0bcb1841fb6674460fd8dc2d` | 2018-07-09 | - | Fix testParameters | reason: tests only - no package runtime change |
| `e4d0d89acd2dc7f49460933c3a2562677a588d41` | 2018-07-09 | pyppl/__init__.py | Fix tutorials according to previous update. | reason: legacy pyppl module removed from repository - no current runtime code |
| `a2c5c1137cab424ebf42e0a6426a918af32f5c24` | 2018-07-01 | pyppl/runners/runner_ssh.py | Fix ssh runner. | reason: legacy pyppl module removed from repository - no current runtime code |
| `d8d079b87ad8409a9d6cca3bcbb9353e7b3dd701` | 2018-06-26 | pyppl/job.py | Fix bin/pyppl; Change the strategy of renaming files with same basename. | reason: legacy pyppl module removed from repository - no current runtime code |
| `e2df5bed37de9f6cf61d46d4628ba0780fe83f69` | 2018-06-22 | pyppl/job.py | Fix #30 | reason: legacy pyppl module removed from repository - no current runtime code |
| `54ae2d4b20d98043785c56be4c4d00e34fa876a7` | 2018-06-22 | pyppl/__init__.py | Fix p.runner=x not effective | reason: legacy pyppl module removed from repository - no current runtime code |
| `3faff469c28aa40112781441a33d3bb25a7494c2` | 2018-06-20 | pyppl/templates/template.py | Fix typo | reason: legacy pyppl module removed from repository - no current runtime code |
| `ab1520c7dacff9a03dfb0fe0168d64191657b262` | 2018-06-19 | pyppl/__init__.py | Fix #31, again. Use proc.config["runner"] to set profile and proc.props["runner"] to save the real runner. | reason: legacy pyppl module removed from repository - no current runtime code |
| `37cc4f9df99bf142d857f017a266f55016db461f` | 2018-06-08 | pyppl/__init__.py | Add proc.infile to swith {{in.infile}} to path in job.indir, original path or realpath; optimize proc tree (make Proc hashable); fix #31; fix #29; add try except to utils.varname; adopt testly for test; fix delegate bug in aggr.copy. | reason: legacy pyppl module removed from repository - no current runtime code |
| `bab1084ce117d78e8344a5e65e7d91845829868e` | 2018-05-23 | pyppl/templates/template.py | Fix template R function with -Inf | reason: legacy pyppl module removed from repository - no current runtime code |
| `1a8a7c52c27af6b8652fc31e209ef81023380b40` | 2018-05-09 | pyppl/parameters.py | Fix template R function. | reason: legacy pyppl module removed from repository - no current runtime code |
| `8ae56c18567ac5d108fbb41e3212d20f1725f2f6` | 2018-05-08 | pyppl/templates/template.py | Add utils.tostr; fix template R function. | reason: legacy pyppl module removed from repository - no current runtime code |
| `554f4e55f9a2316cf07096952d4ae0857e4225b4` | 2018-04-27 | pyppl/__init__.py | Fix conflicts. | reason: legacy pyppl module removed from repository - no current runtime code |
| `5df04f05508fdab01b2037df86b7055e1d58c8e6` | 2018-04-27 | pyppl/__init__.py | Fix utils.parallel conflicts. | reason: legacy pyppl module removed from repository - no current runtime code |
| `ced71e610d7ba23aed87c3ede4e0b5d91bf34f60` | 2018-04-26 | pyppl/__init__.py | Fix a process copy issue. | reason: legacy pyppl module removed from repository - no current runtime code |
| `dd4c351162f60dde1a6838544e7f694c5e1fe575` | 2018-03-22 | pyppl/__init__.py | Fix a bug that attributes like id, tag, etc are missing from proc in script templating. | reason: legacy pyppl module removed from repository - no current runtime code |
| `ad2d9792ee51e21323f4aea135ba7916b0f91da4` | 2018-03-14 | pyppl/__init__.py | Fix suffix issue; fix channel being changed when cbind to another channel. | reason: legacy pyppl module removed from repository - no current runtime code |
| `300555ed3f8484d3bb93c72575cb5eca3f81d9b1` | 2018-03-07 | pyppl/runners/runner_sge.py | Fix job names for sge, slurm runners. | reason: legacy pyppl module removed from repository - no current runtime code |
| `8b59a81147de1e9e8f6a6fecdc5544c4181273eb` | 2018-03-06 | pyppl/job.py | Fix stdout, stderr output files not generated. | reason: legacy pyppl module removed from repository - no current runtime code |
| `abf326b3d92f9bea2552b4987d70bdd6343c6b7f` | 2018-03-02 | - | Fix tests. | reason: tests only - no package runtime change |
| `bf35101ee81be74bcbcf71934a11b846d4537523` | 2018-03-01 | pyppl/__init__.py | Fix multiple line log bug. | reason: legacy pyppl module removed from repository - no current runtime code |
| `3d013e37f3bfafd296b8333ab7462f63f305a2d4` | 2018-03-01 | pyppl/job.py | Fix job status SUBMITTING showing as DONE in progressbar. | reason: legacy pyppl module removed from repository - no current runtime code |
| `141939f11e93d4a05825f8c76c8ed9ad01bec832` | 2018-02-28 | pyppl/__init__.py | Fixed a aggr delegate bug and a logger handler issue. | reason: legacy pyppl module removed from repository - no current runtime code |
| `717bbfadf3639c4f4fb75a4d7f53695d71150fda` | 2018-02-27 | pyppl/__init__.py | Fix debug information not showing from script for python3 | reason: legacy pyppl module removed from repository - no current runtime code |
| `3dee9f0ff9bc72f440459e9d216c0ad0b75e38c4` | 2018-02-26 | pyppl/__init__.py | Big fixes. | reason: legacy pyppl module removed from repository - no current runtime code |
| `248bf941e948b7e55adee53ec8f10366cc0527b6` | 2018-02-25 | pyppl/job.py | Fix progressbar for current job. | reason: legacy pyppl module removed from repository - no current runtime code |
| `48024a79688563e01f3d40531525407c356e8711` | 2018-02-09 | - | Fix assertRaisesRegex for python3 | reason: tests only - no package runtime change |
| `0b3732668b3f59cb957a39800e2ca91fe4d602d0` | 2018-01-30 | - | Fix some typos in README | reason: docs/CI workflow only - no runtime change |
| `bc5022134dc1ffb5c9267ce26465e5b928d819ed` | 2018-01-25 | pyppl/__init__.py | Fix a bug using different runner. | reason: legacy pyppl module removed from repository - no current runtime code |
| `a5d758a11379135e08d4797615348886de99c6b7` | 2018-01-24 | pyppl/__init__.py | Allow Channel.rowAt, colAt to fetch multiple records; fix retry bug. | reason: legacy pyppl module removed from repository - no current runtime code |
| `a3919dfa167b98014d4dff6265a018b98bc112c8` | 2018-01-23 | pyppl/aggr.py | Fix a bug when aggr is copied but order of its starts and ends cannot be kept. | reason: legacy pyppl module removed from repository - no current runtime code |
| `17863002588cb4f62dc2281f0c28e635cb25baeb` | 2018-01-23 | pyppl/job.py | Fix retrying bug. | reason: legacy pyppl module removed from repository - no current runtime code |
| `0940b96740c31e01bf7bf7d3089461675498244f` | 2018-01-22 | pyppl/job.py | Fix _parseComments for interal template engine. | reason: legacy pyppl module removed from repository - no current runtime code |
| `75127c9cdcad4721155745147c2b405808d99bf2` | 2018-01-05 | pyppl/runners/runner.py | Fix log information when submitting jobs. | reason: legacy pyppl module removed from repository - no current runtime code |
| `360dc13d5319f789dda919619291016372fd464c` | 2018-01-05 | pyppl/__init__.py | Separate watch process; fix some tests for the branch. | reason: legacy pyppl module removed from repository - no current runtime code |
| `4a7aa7f4cdb275336d3256ccb1c85a727f821e92` | 2018-01-02 | pyppl/templates/template.py | Add fn2, prefix2 functions for internal template; fix #27 | reason: legacy pyppl module removed from repository - no current runtime code |
| `fe6611cc65cc4678e5a2608408acdda51d523beb` | 2017-12-27 | pyppl/__init__.py | Fix #24: merge profile and runner. profile is now an alias of runner, it will be finally removed. | reason: legacy pyppl module removed from repository - no current runtime code |
| `52b780c75eab23b9fc74974b602f38cd500372fe` | 2017-12-25 | pyppl/templates/template_pyppl.py | More details when internal template failed to render (Fix #25) | reason: legacy pyppl module removed from repository - no current runtime code |
| `bd7172c2a174a6080450890a587112db42dbe4a4` | 2017-12-04 | - | Update Makefile; fix a test issue. | reason: docs/CI/test configuration only - no runtime change |
| `eadf4162b4ec2aec8b01c61924c4e8650a79b66e` | 2017-12-04 | pyppl/__init__.py | Add yaml support for config file. Fix #26 | reason: legacy pyppl module removed from repository - no current runtime code |
| `75f4012a1961bba665e6dcbd82b661b3f3013526` | 2017-11-17 | pyppl/parameters.py | Fix params loaded from file get overwriten; reformat help page for parameters. | reason: legacy pyppl module removed from repository - no current runtime code |
| `cc439785f0d81d801c64cd090ceea42de3b87795` | 2017-11-15 | pyppl/__init__.py | Fix some testing issues; add active thread counts in debug information. | reason: legacy pyppl module removed from repository - no current runtime code |
| `a1c8e7fd1f0f3aa79ee5adbe3498b02ce04d8e4f` | 2017-11-03 | pyppl/__init__.py | Fix resume assignment issue. | reason: legacy pyppl module removed from repository - no current runtime code |
| `b13a0da6c4995df209414048c927a8c0a315f90f` | 2017-11-02 | pyppl/runners/runner_queue.py | Fix job id not saved for runner_sge. | reason: legacy pyppl module removed from repository - no current runtime code |
| `c61a1202b500724cb6f465864718521bd4f811ff` | 2017-10-31 | pyppl/aggr.py | Fix Aggr delegate problems. | reason: legacy pyppl module removed from repository - no current runtime code |
| `f0b9158e7128a4bdb7e898f14cd1d0e89eb25ca0` | 2017-10-27 | pyppl/__init__.py | Fix codacy issues. | reason: legacy pyppl module removed from repository - no current runtime code |
| `781e50dd4b3f2ca2e127b055b1ff81c6683f4298` | 2017-10-20 | pyppl/__init__.py | Fix resuming issues. | reason: legacy pyppl module removed from repository - no current runtime code |
| `ded2704260b5a1a0fb89bacac89a846f0264f8de` | 2017-10-19 | pyppl/__init__.py | Fix export cache if no expart assigned; fix input with callback if it returns a list of tuples. | reason: legacy pyppl module removed from repository - no current runtime code |
| `22fab2e9e37ed765064f2d37b7995322fbc549ac` | 2017-10-19 | pyppl/job.py | Fix template internal function: quote | reason: legacy pyppl module removed from repository - no current runtime code |
| `b0bee8f282b1c28759eda94c15e82b9579f324a5` | 2017-10-18 | pyppl/__init__.py | Add rowAt for channel; add header argument for Channel.fromFile; fix brings values saved in proc.settings. | reason: legacy pyppl module removed from repository - no current runtime code |
| `5a1c065798f6607b5492ce00ae08e23c97d70b82` | 2017-10-12 | pyppl/__init__.py | Fix a but that flowchart has unused processes. | reason: legacy pyppl module removed from repository - no current runtime code |
| `1df24879cd015204d52197a7335ad58f91dcf644` | 2017-10-12 | pyppl/aggr.py | Fix a bug when assign starts/ends for Aggr. | reason: legacy pyppl module removed from repository - no current runtime code |
| `eddd4121974292b1e710c2801753830d7235f242` | 2017-10-06 | pyppl/channel.py | Fix codacy issues. | reason: legacy pyppl module removed from repository - no current runtime code |
| `91ac610b06e101ff88b2b2670ea53f78d4c0027b` | 2017-10-02 | pyppl/job.py | Fix output channel key sequence does not keep. | reason: legacy pyppl module removed from repository - no current runtime code |
| `714dfb143cb26e2a77f9adb278ef70e0ef496d0b` | 2017-09-26 | pyppl/__init__.py | Fix a dictUpdate bug. | reason: legacy pyppl module removed from repository - no current runtime code |
| `78e616a414faeb4db236fd6575800b3f96399919` | 2017-09-25 | pyppl/__init__.py | Fix a bug with output files checking. | reason: legacy pyppl module removed from repository - no current runtime code |
| `8c4bd5a806c8a12a2317eea59399b75e0a1a8bc5` | 2017-09-22 | - | Add test for #16 | reason: tests only - no package runtime change |
| `9b0a005228e8ac983cf0c519461262522413d506` | 2017-09-22 | pyppl/__init__.py | Fix setup.py | reason: legacy pyppl module removed from repository - no current runtime code |
| `2b360b48d3861e1d736c2adc8220eacfd82f6122` | 2017-09-20 | pyppl/templates/template_jinja2.py | Fix tests on WSL. | reason: legacy pyppl module removed from repository - no current runtime code |
| `c0385fcdc27ff2599b91deef85f02583f0f92c70` | 2017-09-19 | pyppl/__init__.py | Fix flowchart rendering and add more tests for it. | reason: legacy pyppl module removed from repository - no current runtime code |
| `f9353dd42568563b524f53b878bf17ba6f40426b` | 2017-09-14 | pyppl/job.py | Fix expart bug for Job | reason: legacy pyppl module removed from repository - no current runtime code |
| `72c533f0c079915a52207b8263b2ab2377cb9b93` | 2017-09-13 | pyppl/__init__.py | Fix a bug for export | reason: legacy pyppl module removed from repository - no current runtime code |
| `d2f14b5364321d26195f4cd73757aec6dba4155a` | 2017-09-07 | pyppl/__init__.py | Fix a proc relation bug. | reason: legacy pyppl module removed from repository - no current runtime code |
| `51a6aa60470d8d73a0b4dcb5ffea0ae5b018427b` | 2017-09-07 | pyppl/__init__.py | Hide some unnecessary props in logs; fix a utils.split bug | reason: legacy pyppl module removed from repository - no current runtime code |
| `8755385719b7136df3af0b9f74fa8c17976a5d38` | 2017-09-06 | pyppl/utils.py | Fix a bug that fails to get the proc name if assignment is in the top frame. | reason: legacy pyppl module removed from repository - no current runtime code |
| `beeee941fd3417877e35aab47ddbe5de2af3315b` | 2017-08-23 | pyppl/helpers/job.py | Fix a bug for bring files; Make format.helpers.py2r recursively available for r object | reason: legacy pyppl module removed from repository - no current runtime code |
| `3555dcbd487ed0e5ba01ce04112ec3386ac9ce41` | 2017-08-21 | pyppl/helpers/proc.py | Exclude expart as suffix factor; fix bug with single quote in placeholder. | reason: legacy pyppl module removed from repository - no current runtime code |
| `553aab51f10a2930ad3a7442b3b87ebe4ec22483` | 2017-08-17 | pyppl/helpers/job.py | Resume implemented, need some tests. #20 | reason: legacy pyppl module removed from repository - no current runtime code |
| `a3ebee85714507514b822cefaacff267613d7668` | 2017-08-11 | pyppl/helpers/proc.py | fix #18 | reason: legacy pyppl module removed from repository - no current runtime code |
| `aa7bd102918d6bf5ec2a4e1aed02f24c45d9444c` | 2017-08-11 | pyppl/runners/runner_dry.py | fix #18 | reason: legacy pyppl module removed from repository - no current runtime code |
| `9b969b4ef47815fcef4ac5ec18dc5bfbb4c4853a` | 2017-08-09 | pyppl/helpers/proc.py | Fix a bug for _suffix | reason: legacy pyppl module removed from repository - no current runtime code |
| `5cb1d10a3db21fbf7caa5665359705e14fa7c3ee` | 2017-08-09 | pyppl/helpers/utils.py | Fix module import for placeholders so modules can be used in lambda | reason: legacy pyppl module removed from repository - no current runtime code |
| `8f611ee88650f6478acff3874575d774d141c039` | 2017-08-09 | pyppl/runners/runner.py | Fix a bug for script interactive log. | reason: legacy pyppl module removed from repository - no current runtime code |
| `fb63b2f26ee80f87989702286418063584869e90` | 2017-08-08 | pyppl/helpers/parameters.py | Fix a unicode bug for params.loadCfgfile | reason: legacy pyppl module removed from repository - no current runtime code |
| `38430938de9b4df12a81fde2736115fcf6bd0279` | 2017-08-07 | - | Fix length of dashes in bin/pyppl. | reason: legacy pyppl CLI script only - removed from current runtime |
| `b85e6474e1179b8754084938268d5eb5753a30a4` | 2017-08-04 | - | Fix a bug for bin/pyppl | reason: docs/tests/CI metadata only - no runtime change |
| `d5d8a0fba27ce5fd4da1be5836ea9293d2fa3b08` | 2017-08-04 | pyppl/helpers/job.py | Add compare to bin/pyppl to compare the configs of 2 procs; save configs to proc.settings; Clearer message for utils.format when error occurs; Optimize placeholder funcs; Fix some python3 bugs. | reason: legacy pyppl module removed from repository - no current runtime code |
| `1f5173cadf3580751d206249e2008916375248c8` | 2017-08-02 | pyppl/helpers/parameters.py | Value error raised when a space in proc`s tag; desc can be specified when copy a proc; Default log file will be used when logfile is set to True in config file; Fix a bug when print log in script; | reason: legacy pyppl module removed from repository - no current runtime code |
| `20269e07d4485fa46ff81ed49791d7f6a751e715` | 2017-08-02 | pyppl/runners/runner_queue.py | Bug fixes. | reason: legacy pyppl module removed from repository - no current runtime code |
| `9796f973af878a21d8cd4bb99c25bc2934b2ef0b` | 2017-08-01 | pyppl/helpers/job.py | Implement #10 | reason: legacy pyppl module removed from repository - no current runtime code |
| `497884d7ae3a69c04da6c25fc0473459e0339a61` | 2017-08-01 | pyppl/helpers/job.py | Implement #13 | reason: legacy pyppl module removed from repository - no current runtime code |
| `25b3a07b4d35290b4d68402df6d27792a7a126c1` | 2017-08-01 | pyppl/helpers/proc.py | Bug fixes. | reason: legacy pyppl module removed from repository - no current runtime code |
| `dc0fedc4b698c6033786eb2dea68b28c4cef1987` | 2017-07-31 | pyppl/helpers/proc.py | Fix a bug that threads do not exit after process is done. Alias allow in configuration | reason: legacy pyppl module removed from repository - no current runtime code |
| `0eece2c71f9f4bff517b99454ad33c85cf856db9` | 2017-07-27 | pyppl/helpers/job.py | Fix bugs when more then 2 infiles with same basename; placeholder shortcuts revised accordingly. | reason: legacy pyppl module removed from repository - no current runtime code |
| `7db18e49c6b8480fe14e104e7fbc930448437f01` | 2017-07-20 | pyppl/helpers/job.py | use {{brings.infile}} to access bring-in file; fix a bug for bring-in file when base file is renamed in job.indir | reason: legacy pyppl module removed from repository - no current runtime code |
| `14b0c3875c338478e03767520d53cf8e5d3354fd` | 2017-07-10 | pyppl/helpers/__init__.py | Items of proc.args now can be set by proc.args.key=xxx; change start sign in log; other fixes. | reason: legacy pyppl module removed from repository - no current runtime code |
| `99644c4c40cd3fb6ead425262c9d146761333fe3` | 2017-07-03 | pyppl/helpers/job.py | Proc id now can be assigned when it`s constructed; Implement #7 | reason: legacy pyppl module removed from repository - no current runtime code |
| `7009c791786831151063c88b386ecd289402ab6f` | 2017-07-03 | pyppl/runners/runner_ssh.py | Fix problems with key files for ssh runners | reason: legacy pyppl module removed from repository - no current runtime code |
| `26316298dd2050c7799d37a8c25097e9093323c3` | 2017-07-03 | pyppl/runners/runner_ssh.py | Fix #9 | reason: legacy pyppl module removed from repository - no current runtime code |
| `ef20f9b4dfa0168be5ae37d3848c15c023fd43a7` | 2017-07-02 | pyppl/helpers/aggr.py | Procs for aggrs will be copied; Fix suffix calculation for proc with aggrs. | reason: legacy pyppl module removed from repository - no current runtime code |
| `a931bd7054716f11e7f05acbb30ac19cc7449e0a` | 2017-06-29 | pyppl/helpers/job.py | Add more shortcuts for placeholders; Other fixes. | reason: legacy pyppl module removed from repository - no current runtime code |
| `48e190331eb452d35b16ab6e49b75cb33f1a3410` | 2017-06-27 | pyppl/helpers/job.py | ~/.pyppl.jons is now the default config file; Fix #8; Add callfront; Allow empty input; Change placeholders for bring files from "xxx.bring" to "bring.xxx" | reason: legacy pyppl module removed from repository - no current runtime code |
| `f92410b6373f56a96babb4ad2d3a4e58825736eb` | 2017-06-17 | - | Fix testing files in Windows 10 bash | reason: tests only - no package runtime change |
| `d6951b360235defe79cfc43811d014cde27b1091` | 2017-06-15 | pyppl/helpers/job.py | Fix bring orig report twice. | reason: legacy pyppl module removed from repository - no current runtime code |
| `e2ccee2784bc2874e494796b5ebab5a7ec63f2ab` | 2017-06-14 | pyppl/helpers/channel.py | Fix toy example in README.md; channel.collapse now returns the most common directory; original properties are also added to placeholders; | reason: legacy pyppl module removed from repository - no current runtime code |
| `0eb669297e41c8fbc28ceaee9627b748b3c6cd22` | 2017-06-13 | - | Try to fix gitbook error compiling placeholder.md | reason: docs/CI workflow only - no runtime change |
| `47faaf3f914276d92d920392263137a29b80204b` | 2017-06-13 | - | Try to fix gitbook error compiling placeholder.md | reason: docs/CI workflow only - no runtime change |
| `b6100d690fb9228c87dd8e51556eb291d922943c` | 2017-06-13 | - | Try to fix gitbook error compiling placeholder.md | reason: docs/CI workflow only - no runtime change |
| `d88bdf97430c053ae8a476cf4025ad54a361e3a7` | 2017-06-13 | - | Try to fix gitbook error compiling placeholder.md | reason: docs/CI workflow only - no runtime change |
| `91b2ce06edc4b6b47ca173e7dec95fc52191d767` | 2017-06-13 | - | Try to fix gitbook error compiling placeholder.md | reason: docs/CI workflow only - no runtime change |
| `53525104b368166ef03a221e676ced73fdfde50f` | 2017-05-30 | pyppl/helpers/utils.py | Fix utilfs.dirmtime if file not exists; add pyppl-cli | reason: legacy pyppl module removed from repository - no current runtime code |
| `bf47e5c8b2f1f99716536ab617b248cccd5eb4c3` | 2017-05-10 | pyppl/helpers/proc.py | Fix https://www.gitbook.com/book/pwwang/pyppl/discussions/5 | reason: legacy pyppl module removed from repository - no current runtime code |
| `ad683f77face93a2d1f3db3b1afec9209b8d86fe` | 2017-05-09 | pyppl/helpers/channel.py | Fix bugs: channel._tuplize does not change list to tuple any more. | reason: legacy pyppl module removed from repository - no current runtime code |
| `6fe8271a59caa31a4149336ee5e02633715b3425` | 2017-05-02 | pyppl/helpers/aggr.py | Change pyppl.dot to pyppl.flowchart; And channel.fromFile method; Add aggr.addProc method; Fix proc/aggr copy bugs; Fix utils.varname bugs. | reason: legacy pyppl module removed from repository - no current runtime code |
| `4ce1ce0f04d7d619f41f420ba8b52148fcdf28f5` | 2017-04-27 | pyppl/helpers/proc.py | Fix log flag for process properties | reason: legacy pyppl module removed from repository - no current runtime code |
| `b1e93be4646027adc77414b70df9da1c213945a9` | 2017-04-27 | api.py | Fix *args not showing in API docs; add relative path support for script template; change some log to info level | reason: legacy pyppl module removed from repository - no current runtime code |
| `3208f35474b03ef494a43ccf6c9828d7464aa7a0` | 2017-04-27 | pyppl/helpers/proc.py | Fix docstring of _buildBrings not showing in api.md | reason: legacy pyppl module removed from repository - no current runtime code |
| `1e2c483d190eb51ee24a8fe8f657fc5aa9cf0d64` | 2017-04-27 | pyppl/helpers/proc.py | Fix gitbook build error | reason: legacy pyppl module removed from repository - no current runtime code |
| `c5c9881479027ebdeddbe1e443041b4622e8c873` | 2017-04-26 | pyppl/helpers/proc.py | Overwrite input file if it exists and not the same file; fix varname bug when there are dots in the function name. | reason: legacy pyppl module removed from repository - no current runtime code |
| `70fe7c47a74d744b632546c5213c0783a9ae7da4` | 2017-04-26 | pyppl/helpers/proc.py | Fix proc depends on mixed list of procs and aggrs | reason: legacy pyppl module removed from repository - no current runtime code |
| `a35f3304363ba00e3f006569176709ed0b721739` | 2017-04-18 | pyppl/helpers/job.py | Fix bugs when export if outfiles are links; change default export method to move; add id and tag to calculate suffix for proc; add timer; add isRunning for job so that even if the main thread quit, we can still retrieve the job status; | reason: legacy pyppl module removed from repository - no current runtime code |
| `ac9e931c97dff1f605cdb54c4e23f61d60736ef5` | 2017-04-13 | pyppl/runners/runner_local.py | Fix local runner not waiting (continuiously submitting jobs). | reason: legacy pyppl module removed from repository - no current runtime code |
| `af3bd3f0ae49a77deb42f5d5b1523fb0064279de` | 2017-04-13 | pyppl/__init__.py | Version:0.4.0; Add use job class for jobs in a proc; Use "1,2 3,4" for channel.fromArgs for multi-width channels; Add rbind, cbind, slice for channel; Add alias for some proc properties; Remove callfront for proc; Add export cache mode; Add gzip export support (#1); Unify loggers; Use job cache instead of proc cache so that a proc can be partly cached; Rewrite buildInput and buildOutput; Use job to construct runners; | reason: legacy pyppl module removed from repository - no current runtime code |
| `394678b9cc0ca3987d59384bf2939815dc5ff3f7` | 2017-04-07 | pyppl/runners/runner_sge.py | Fix sge runner no emails received. | reason: legacy pyppl module removed from repository - no current runtime code |
| `9c7fae8356b4208fb8076b1256df7b24b2ce2466` | 2017-03-03 | pyppl/helpers/channel.py | Fix channel._tuplize not recognizing unicode; add channel expand and collapse; add run for ssh runner but more to test. | reason: legacy pyppl module removed from repository - no current runtime code |
| `d98eeb48ea599657e573e3e0f5714502252eacaa` | 2017-02-28 | pyppl/helpers/proc.py | Fixed #3; fixed other bugs | reason: legacy pyppl module removed from repository - no current runtime code |
| `dada5a9cb7308efbd072b39fab0a4b6b7bcf2269` | 2017-02-20 | pyppl/helpers/channel.py | Add more debug information; allow other type other than string in strtpl; add callfront to allow set props before run; fix text file busy for sshRunner; add toList for channel; | reason: legacy pyppl module removed from repository - no current runtime code |
| `bed6925586f0e8f6ab7c941d5cfde8acee23a8f8` | 2017-02-10 | pyppl/helpers/proc.py | Fix pictures in DOCs not showing. | reason: legacy pyppl module removed from repository - no current runtime code |

## Pre-fix verification (parent run)

Each test's `pre_fix_commit` was checked out in a temporary git worktree, `tests/property/` was copied there, and the test was run with the repository venv (`PYTHONPATH=<worktree>`). "failed" = an assertion failed on pre-fix code; "errored" = collection/import error because a symbol or API used by the test did not exist yet at the pre-fix commit. Raw results: `tests/property/verification.json`.

| test nodeid | pre-fix commit | result at pre-fix | observed |
|---|---|---|---|
| `tests/property/test_utils_properties.py::test_brief_list_order_invariant` | `daa9e9bbf6688463fe9d1ece1d5f80a47c56101e` | errored at pre-fix |  |
| `tests/property/test_utils_properties.py::test_update_dict_merge_semantics` | `d81b6f3357af848da2dcabae79ea297c36d89130` | errored at pre-fix |  |
| `tests/property/test_utils_properties.py::test_mark_get_marked_meta_contract` | `34deb54f390f622cd713131bd7677914f5095ada` | errored at pre-fix |  |
| `tests/property/test_utils_properties.py::test_load_pipeline_argv_restore_and_spec` | `eace1356f1fe10edbc97c523b96d776f6c853d10` | errored at pre-fix |  |
| `tests/property/test_utils_properties.py::test_load_pipeline_pipen_instance_kwargs` | `3fde87c436424f57497dc004db9592c85eac5103` | errored at pre-fix |  |
| `tests/property/test_utils_properties.py::test_get_mtime_regular_and_char_devices` | `8f8a82a691abe86b19de0de24cb6458a0c2c907b` | failed (assertion) at pre-fix | E    +      where LocalPath('/dev/null') = PanPath('/dev/null') |
| `tests/property/test_utils_properties.py::test_fake_symlink_detection_and_mtime` | `f56e1a43ea3fec61362f65f1a6f6920c767bbcb4` | failed (assertion) at pre-fix | E       tmp_path=PosixPath('/tmp/pytest-of-pwwang/pytest-490/test_fake_symlink_detection_an0'), |
| `tests/property/test_utils_properties.py::test_desc_from_docstring_inheritance` | `25c3075d13d40a7ca858043dbca0d76c03e79977` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_set_data_wraps_str_and_bytes` | `08db202f3fa1fc7e805d23cf4f4a3637c11f486a` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_set_starts_validation_and_nesting` | `38b326fb67646da9d5777d82e33020f9c34db36e` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_proc_name_resolution` | `af39c763d3133e2f50cda938f113529a90812ea3` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_proc_subclass_option_inheritance` | `3f7c633c154c67945314c54d9dca1284ed60422c` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_proc_gc_output_sorted_by_index` | `e7f961879afcb56e83fa7bc5ced1c2431a62dd76` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_job_log_indicator_uses_proc_size` | `69fc4e701a2e94b4c4ce4d1e1275f2b4d7294957` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_proc_log_format_error_handling` | `a94c51a5ad0c701ff5afda9397255a871329a5ed` | failed (assertion) at pre-fix | 1 failed in 1.83s |
| `tests/property/test_pipen_proc_properties.py::test_job_prepare_no_script_calls_hook_with_output` | `266d955643e48dd6c00b5ef5fab0940170d5e867` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_pipen_setup_hook_runs_once_for_subclass_and_base` | `615fd3e3afa16a6432a6e80aeffc309ac9dbb51e` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_procgroup_add_proc_no_duplicate_starts` | `eb42ff04be35556178db057ac3cb75032e7df7a6` | errored at pre-fix |  |
| `tests/property/test_pipen_proc_properties.py::test_template_engine_exception_name_and_lookup` | `c2bd5ff0e21b95458a363faedf1855f545d799e2` | errored at pre-fix |  |
| `tests/property/test_channel_properties.py::test_expand_dir_preserves_columns_and_order` | `a581093e33dc80bb3e2a07b44d065f493f65e883` | errored at pre-fix |  |
| `tests/property/test_scheduler_properties.py::test_gbatch_init_proc_export_dir_and_labels` | `afd7df31ed00976909b7886f8d05915e7dd06da0` | failed (assertion) at pre-fix | E       # The test always failed when commented parts were varied together. |
| `tests/property/test_scheduler_properties.py::test_scheduler_fs_shared_contract` | `6e5d44fe05b2c70e278e2d0d210c2031833a91a1` | failed (assertion) at pre-fix | assert cls.fs_shared is fs_shared |
| `tests/property/test_scheduler_properties.py::test_gbatch_init_proc_cleanup_does_not_mask_error` | `264a4fb01d176f2f3b59686c95c4b5913baa79b1` | failed (assertion) at pre-fix | E   assert [] == [True] |

Summary: 23 mapped tests; errored: 17, failed (assertion): 6.
