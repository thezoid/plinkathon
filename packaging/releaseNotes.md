**Windows, without Python:** download the file that ends in `windows.zip`, unzip it and double-click `plinkathon.exe`. The [setup guide](https://github.com/thezoid/plinkathon/blob/main/docs/guide/README.md) goes from there to the first ball on stream.

**Check the download.** In PowerShell, in the folder with the zip:

```
Get-FileHash .\plinkathon-*-windows.zip
```

The long value it prints must be the one next to that file in `SHA256SUMS.txt` below. Capital letters do not matter. With the GitHub CLI, `gh attestation verify plinkathon-vX.Y.Z-windows.zip --repo thezoid/plinkathon`, with the name of your file, also proves that this repository built it.

**Windows may warn you.** The app is not signed yet, so Windows can say it protected your PC. If the value matched, choose **More info**, then **Run anyway**.
