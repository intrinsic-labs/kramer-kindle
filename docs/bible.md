# Bring your own Bible EPUB

No ESV text ships with this project. The Bible app and its importer are code;
your EPUB and the generated chapter files remain your own local data.

## Get an EPUB from Crossway

Checked on 27 November 2026: Crossway lists the
[ESV Classic Reference Bible ebook](https://www.crossway.org/books/esv-classic-reference-bible-ebook/)
as a downloadable ebook at **$0.00**, with an EPUB ISBN. Its product page says
ebooks are for personal use and can be read on multiple devices. It does not
give permission to publish the whole Bible with this project.

1. Open that product page and obtain the ebook through Crossway’s account and
   checkout process. The listed price is free; account/download access was not
   tested while preparing this guide.
2. In your Crossway digital library, choose **EPUB**. Crossway’s
   [ebook FAQ](https://www.crossway.org/faq/) recommends that format and explains
   downloading from the account’s bookshelf. Save the file on your Mac.
3. Keep the EPUB and its copyright notice for your own use. Crossway’s
   [permissions page](https://www.crossway.org/permissions/) retains copyright
   and sets limits on public quotation; it is not a grant to redistribute the
   complete text or generated chapter files.

Use the product/account page rather than a guessed direct file URL. If the
free offer changes or is unavailable to you, obtain a licensed EPUB from
Crossway or use a compatible EPUB you already own, subject to its terms.

## Import and send it

You need Python 3.9 or newer on your Mac; the importer uses the standard
library only. Complete [device installation and SSH configuration](install.md)
before the upload step. From the repository root, replace the example input
path with your EPUB:

```sh
bin/bible-build "$HOME/Downloads/my-bible.epub" bible-out
```

The importer writes chapter JSON under bible-out/text and reports the books,
chapters and verses found. It checks for all 66 books and their expected
chapters and stops without writing output if that check fails. Do not use
--force to hide a missing-book error. A successful build is the prerequisite
for uploading:

```sh
bin/bible-put bible-out
```

The upload stages the text beside the previous copy, then swaps it in at
/mnt/us/bible/text. It preserves your marks and reading place. Open Bible from
Home, choose a book and chapter, and check verse numbers, a footnote and a
cross-reference. Test before deleting your EPUB or old backups.

## Compatibility and privacy

The current importer is designed for Crossway’s EPUB filenames and HTML, not
arbitrary EPUBs. Its parser in `apps/bible/build/epub.py` expects numbered
book files with names such as b01.00.Genesis.text.html, and separate footnotes
and crossrefs files. A different owned EPUB can be tried with the same command,
but may require an importer adaptation; ownership alone does not make its
structure compatible. DRM-protected ebooks are not supported.

The generated bible-out folder is ignored by Git. Keep your source EPUB
outside the checkout too. Do not attach either to issues or publish them as
fixtures. Report a conversion problem using the error and filenames, without
sharing the copyrighted text.
