"""Download only licensed datasets from fixed publisher URLs; never follow dataset message URLs."""

import argparse
import hashlib
import json
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import httpx

SOURCES = {
    "mendeley": {
        "page": "https://data.mendeley.com/datasets/f45bkkt8pr/1",
        "url": "https://data.mendeley.com/public-files/datasets/f45bkkt8pr/files/edb361de-918d-469f-9106-e84823830665/file_downloaded",
        "member": "Dataset_5971.csv",
        "filename": "mendeley.csv",
        "license": "CC BY 4.0",
        "task": "sms_smishing",
        "citation": "Mishra and Soni (2022), DOI:10.17632/f45bkkt8pr.1",
        "publisher_archive_sha256": "9bbf3188fdad81495d8e82825648b9b63b53fc86841a3d26c02629990b233cc3",
    },
    "kannada_synthetic": {
        "page": "https://huggingface.co/datasets/anmolshrivastav/scam_ham_india_14_languages",
        "url": "https://huggingface.co/datasets/anmolshrivastav/scam_ham_india_14_languages/resolve/34e2c413aefd2e8f2a6e93177a155f29733290a5/scam_ham_india_14_languages.csv",
        "member": None,
        "filename": "indian_multilingual_synthetic.csv",
        "license": "MIT",
        "task": "synthetic_scam_diagnostic",
        "citation": "anmolshrivastav, Indian Multilingual Scam & Ham SMS Dataset",
        "revision": "34e2c413aefd2e8f2a6e93177a155f29733290a5",
        "synthetic": True,
    },
    "uci_sms": {
        "page": "https://archive.ics.uci.edu/dataset/228/sms+spam+collection",
        "url": "https://archive.ics.uci.edu/static/public/228/sms%2Bspam%2Bcollection.zip",
        "member": "SMSSpamCollection",
        "filename": "uci_sms.tsv",
        "license": "CC BY 4.0",
        "task": "spam_proxy",
        "citation": "Almeida and Hidalgo (2011), DOI:10.24432/C5CC84",
    },
    "phiusiil": {
        "page": "https://archive.ics.uci.edu/dataset/967/phiusil+phishing+url+dataset",
        "url": "https://archive.ics.uci.edu/static/public/967/phiusiil%2Bphishing%2Burl%2Bdataset.zip",
        "member": "PhiUSIIL_Phishing_URL_Dataset.csv",
        "filename": "phiusiil.csv",
        "license": "CC BY 4.0",
        "task": "url_phishing",
        "citation": "Prasad and Chandra (2024), DOI:10.1016/j.cose.2023.103545",
    },
}
MAX_ARCHIVE_BYTES = 25 * 1024 * 1024
MAX_DATA_BYTES = 100 * 1024 * 1024
DOWNLOAD_HOSTS = {
    "archive.ics.uci.edu",
    "data.mendeley.com",
    "prod-dcd-datasets-public-files-eu-west-1.s3.eu-west-1.amazonaws.com",
    "huggingface.co",
    "cdn-lfs.huggingface.co",
    "cdn-lfs-us-1.hf.co",
    "cas-bridge.xethub.hf.co",
}


def download(name, destination):
    source = SOURCES[name]
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / (name + ".zip")
    target = destination / source["filename"]
    manifest = destination / (name + ".provenance.json")
    if any(path.exists() for path in (archive, target, manifest)):
        raise ValueError("Download output already exists; use a new destination")
    size = 0
    try:
        with httpx.Client(timeout=30, follow_redirects=False, trust_env=False) as client:
            url = source["url"]
            for _ in range(5):
                request_url = httpx.URL(url)
                if request_url.scheme != "https" or request_url.host not in DOWNLOAD_HOSTS:
                    raise ValueError("Publisher redirect is outside approved download hosts")
                response = client.send(client.build_request("GET", url), stream=True)
                if response.is_redirect:
                    url = str(response.url.join(response.headers["location"]))
                    response.close()
                    continue
                break
            else:
                raise ValueError("Too many publisher redirects")
            try:
                response.raise_for_status()
                with archive.open("xb") as output:
                    for chunk in response.iter_bytes():
                        size += len(chunk)
                        if size > MAX_ARCHIVE_BYTES:
                            raise ValueError("Publisher archive exceeds size policy")
                        output.write(chunk)
            finally:
                response.close()
        archive_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
        if source.get("publisher_archive_sha256") and archive_hash != source["publisher_archive_sha256"]:
            raise ValueError("Publisher archive checksum verification failed")
        if source["member"]:
            with zipfile.ZipFile(archive) as zipped:
                # Read exactly the published member; never extract arbitrary archive paths or code.
                candidates = [
                    item for item in zipped.infolist() if Path(item.filename).name == source["member"]
                ]
                if len(candidates) != 1 or candidates[0].file_size > MAX_DATA_BYTES:
                    raise ValueError("Unexpected publisher archive layout or data size")
                data = zipped.read(candidates[0])
        else:
            data = archive.read_bytes()
        with target.open("xb") as output:
            output.write(data)
        record = {
            **source,
            "dataset": name,
            "downloaded_at": datetime.now(UTC).isoformat(),
            "archive_bytes": size,
            "data_bytes": len(data),
            "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "data_sha256": hashlib.sha256(data).hexdigest(),
            "status": "downloaded",
        }
        manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return record
    except (httpx.HTTPError, ValueError, zipfile.BadZipFile):
        # Leave no partial dataset that a subsequent evaluation could mistake for valid data.
        for path in (archive, target):
            if path.exists():
                path.unlink()
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=list(SOURCES), action="append", required=True)
    parser.add_argument("--output", type=Path, default=Path("datasets/raw/downloads"))
    args = parser.parse_args(argv)
    failed = False
    for name in args.dataset:
        try:
            record = download(name, args.output)
            print(
                json.dumps(
                    {
                        "dataset": name,
                        "status": record["status"],
                        "data_bytes": record["data_bytes"],
                        "sha256": record["data_sha256"],
                    }
                )
            )
        except (httpx.HTTPError, ValueError, zipfile.BadZipFile) as error:
            failed = True
            print(
                json.dumps(
                    {
                        "dataset": name,
                        "status": "unavailable",
                        "error_type": type(error).__name__,
                        "manual_download": SOURCES[name]["page"],
                    }
                )
            )
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
