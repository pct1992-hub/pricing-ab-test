# Data

The customer-level data is not in this repository. Each person who repeats the analysis downloads it from the original source.

## Source and Credit

Karlan, Dean; Zinman, Jonathan, 2020, "Credit Elasticities in Less Developed Economies: Implications in Microfinance", https://doi.org/10.7910/DVN/VCWHAH, Harvard Dataverse, V1.

Dean Karlan and Jonathan Zinman designed and ran the experiment with the lender. The paper is: Karlan, D., and Zinman, J. (2008). Credit Elasticities in Less-Developed Economies: Implications for Microfinance. American Economic Review, 98(3), 1040-1068. https://doi.org/10.1257/aer.98.3.1040

## License

Two sources disagree, as checked on December 30, 2026:

- The dataset page lists CC0 1.0 (public domain), and asks users to cite the dataset.
- `LICENSE.txt` inside the download applies the Creative Commons Attribution 4.0 license (https://creativecommons.org/licenses/by/4.0/) to the data, and the Modified BSD License to the code. It names the American Economic Association as the copyright holder.

This project follows the stricter one. It credits the researchers, links to the source and the license, and says what was changed: the data was grouped and analyzed, and no customer-level records are shared. The analysis code here was written for this project and doesn't copy the authors' code.

## How to Download

1. Open https://doi.org/10.7910/DVN/VCWHAH.
2. In the file list, choose Access File, then ZIP Archive, for "Credit Elasticities - Dataverse Files.zip" (2.8 MB).
3. Fill in the short guestbook form. It asks for a name, email, institution, and five short questions. Then choose Accept.
4. Save the zip file in `data/raw/`. Leave it zipped.

The file's checksum (MD5) is `12f7eefb2aa3157796beacf8667dfce2`. The code checks it before loading.

## Folders

- `data/raw/`: the downloaded file. Git ignores this folder.
- `data/processed/`: grouped results only, with small groups combined.
