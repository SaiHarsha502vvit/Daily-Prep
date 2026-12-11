> [B2-SE syllabus](../README.md) · [L05](../lectures/L05_Build_Release_And_Recovery.md)

# Lab 5. Verify a packaged release locally

Allow 90 minutes. Use JDK 21 and Python 3.10 or later. Start with a passing Lab 2 implementation in a scratch directory, a file `batch.txt` containing `A,3`, and capacity four. Use an empty `build` directory.

1. Run [Lab 1's checker](check_lab1.py) against the candidate. Stop if any compatibility or feature check fails.
2. In the scratch directory, compile the candidate and package the output.
3. Run the archive as shown. Its expected output is `remaining=1 accepted=1 refused=0 invalid=0` and its expected status is zero.
4. Create a second archive without the main-class option and try the same smoke invocation. Record what fails and why this package must not be released.
5. Run the first JAR again. Record its filename and the check result as your local recovery evidence.

```bash
javac -d build BatchCli.java
jar --create --file booking-1.jar --main-class BatchCli -C build .
java -jar booking-1.jar --summary-only 4 batch.txt
jar --create --file booking-no-entry.jar -C build .
java -jar booking-no-entry.jar --summary-only 4 batch.txt
```

<details><summary>Worked checks</summary>

The first archive contains the classes plus the manifest entry for `BatchCli`. The second still contains the classes and the command fails at launch when it cannot find a main manifest attribute. The source checks could pass in both cases. The first archive has a reproducible invocation that restores the expected output.

</details>

Award three points for the qualifying tests, three for the first archive check, two for diagnosing the second archive, and two for a named recovery artifact and its observed result.
