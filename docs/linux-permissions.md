# Linux file read failure

An application may report `Permission denied` even when its input file exists. Compare the effective identity with the file owner and mode before changing permissions.

Run the disposable lab as a non-root user.

```sh
sh scripts/linux-permissions.sh
```

The script makes a temporary file, sets mode `000`, and checks that the current user cannot read it. It then changes only the temporary file to mode `600` and confirms the owner can read the synthetic record. Its trap deletes the temporary directory.

On a real incident, collect these observations without changing the file:

```sh
id
ls -l /path/to/file
stat /path/to/file
```

`ls` and `stat` identify owner and mode. `id` identifies the effective user and groups. A file with mode `600` is readable by its owner. A different user receives the owner, group, or other bits applicable to that identity. An absent file produces a different error. ACLs, directory execute bits, and root privileges require additional checks. The offline function deliberately evaluates only regular-file read bits.

Fix the relevant ownership or read bit after identifying the intended service identity. Verify by reading as that identity and rerunning the original application action. The lab's before and after checks use the same `cat` operation.
