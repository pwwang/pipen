Since `v0.16.0`, `pipen` supports the cloud naively. There are two ways by means of cloud support:

- Run the pipeline locally (or schedulers like `sge`, `slurm`, etc.) and save the files to the cloud.
- Run the pipeline on the cloud.

## Run the pipeline locally and save the files to the cloud

To run the pipeline locally and save the files to the cloud, you need to install `pipen` with cloud support:

```bash
pip install xqute[cloudsh]
# To support a specific cloud service provider
pip install cloudpathlib[s3]
pip install cloudpathlib[gs]
pip install cloudpathlib[azure]
```

The you can directly assign a cloud path as a pipeline working directory:

```python
from pipen import Pipen, Proc, run


class P1(Proc):
    """Sort input file"""
    input = "in:var"
    input_data = ["Hello World"]
    output = "outfile:file:out.txt"
    # Note that out.outfile is on the cloud but the script is executed locally
    # we can use cloudsh to save the output to the cloud
    script = "echo {{in.in}} | cloudsh sink {{out.outfile}}"


class MyPipeline(Pipen):
    starts = P1
    workdir = "gs://mybucket/mypipeline/workdir"
    output = "gs://mybucket/mypipeline/output"


if __name__ == "__main__":
    MyPipeline().run()
```

Like the following figure, the pipeline is run locally but the meta information is grabbed from and saved to the cloud (workdir).
No local files are generated.

For the output files, if a process is a non-export process, the output files are saved to the workdir.
If a process is an export process, the output files are saved to the output directory (export dir).

![Architecture diagram showing how pipen runs pipelines on Google Cloud Batch, with pipeline definitions uploaded to cloud storage and jobs submitted as batch jobs with automatic status tracking.](./pipen-cloud1.png)

!!! warning "A cloud output path must be written with a cloud-aware tool"

    `gs://...` is not a filesystem path. A plain shell redirect cannot create it:

    ```bash
    echo hello > gs://mybucket/out.txt
    # bash: gs://mybucket/out.txt: No such file or directory
    ```

    When the job runs locally but its output lives on the cloud (a cloud
    `workdir` or `outdir`), the script must use a cloud-aware writer, for
    example `cloudsh`:

    ```bash
    echo hello | cloudsh sink {{out.outfile}}
    ```

    This only applies when the job runs on the local machine. Jobs that run on
    the cloud (e.g. with the `gbatch` scheduler) see the bucket mounted, so
    plain redirection works there.

!!! tip "Alternative: let `pipen-gcs` download and upload the files for you"

    If you would rather not write cloud-aware commands in every script, the
    [`pipen-gcs`][5] plugin handles it instead. It works with a **local**
    `workdir`, downloads cloud input files to a local cache, and uploads the
    output files back, so job scripts can treat both as ordinary local paths:

    ```python
    from pipen import Pipen, Proc
    import pipen_gcs  # import to enable the plugin


    class MyProc(Proc):
        input = "infile:file"
        input_data = ["gs://mybucket/path/to/file"]
        output = "outfile:file:{{in.infile.name}}.out"
        # both paths are local at run time
        script = "cat {{in.infile}} > {{out.outfile}}"


    class MyPipen(Pipen):
        starts = MyProc


    # working directory is local; outdir may be local or a cloud path
    MyPipen(workdir="./.pipen", outdir="./myoutput").run()
    ```

    The trade-off:

    - `pipen-gcs` requires a **local** `workdir` — it raises
      `NotALocalPathError` when the workdir is a cloud path.
    - Set the cache with `plugin_opts={"gcs_cache": "/tmp"}`.
    - A job gets a full local copy of its inputs, which keeps the script simple
      but costs transfer time and disk space for large data.
    - `cloudsh` streams instead of copying, so it remains preferable for very
      large files or when a job should read and write the bucket directly.

## Run the pipeline on the cloud

Currently, `pipen` only supports running the pipeline on the cloud with google batch jobs.

To run the pipeline on the cloud, you need to install `pipen` with cloud support:

```bash
pip install xqute[gs]
```

It is used to communicate with google cloud storage files. No `cloudsh` is needed, since operating the cloud files will be happening on the cloud (with the cloud paths mounted to the VM). You also need to have [google cloud sdk][1] installed and configured, which is used to communicate with google batch jobs (submit jobs, get job status, etc.).

```python
from pipen import Pipen, Proc, run


class P1(Proc):
    """Sort input file"""
    input = "in:var"
    input_data = ["Hello World"]
    output = "outfile:file:out.txt"
    # Note that out.outfile is on the cloud but the script is executed locally
    # we can use cloudsh to save the output to the cloud
    script = "echo {{in.in}} | cloudsh sink {{out.outfile}}"


class MyPipeline(Pipen):
    starts = P1
    workdir = "gs://mybucket/mypipeline/workdir"
    output = "gs://mybucket/mypipeline/output"
    scheduler = "gbatch"


if __name__ == "__main__":
    MyPipeline().run()
```

The only difference is that we need to set `scheduler` to `gbatch` (google batch jobs).

As shown in the following figure, the pipeline is run on the cloud platform, and the workdir and export dir will be mounted to the VM. So the process script can directly access the cloud files, no `cloudsh` or `gcloud` tools are needed.

![Cloud execution diagram showing pipeline workdir and output directory mounted to a Google Cloud VM instance, with the process script accessing cloud files directly and pipen managing metadata through cloudpathlib's cache mechanism.](./pipen-cloud2.png)


!!! tip

    While the workdir and output dir are on the cloud, `pipen` needs to communicate with the cloud storage to get and save the meta information of the pipeline (workdir) and also upload/download files if needed. We are using [`yunpath`][2] to manage the cloud paths, which is a wrapper of [`cloudpathlib`][3]. `cloudpathlib` uses a cache mechanism to reduce the communication with the cloud storage, which can greatly improve the performance. If you are running into issues with the local cache (e.g. no space left), you can set the environment variable `CLOUDPATHLIB_LOCAL_CACHE_DIR` to change the cache directory. See more details in the [`cloudpathlib` documentation][4].


[1]: https://cloud.google.com/sdk?hl=en
[2]: https://github.com/pwwang/yunpath
[3]: https://github.com/drivendataorg/cloudpathlib
[4]: https://cloudpathlib.drivendata.org/stable/caching/
[5]: https://github.com/pwwang/pipen-gcs
