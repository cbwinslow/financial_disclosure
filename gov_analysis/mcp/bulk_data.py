import os
import zipfile
import csv
import io
import hashlib
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List, Iterator, Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import tempfile

import requests
from tqdm import tqdm
import aiohttp

from gov_analysis.config import settings

logger = logging.getLogger(__name__)


class BulkDataType(str, Enum):
    CANDIDATES = "cn"
    CANDIDATE_SUMMARY = "candidate_summary"
    COMMITTEES = "cm"
    COMMITTEE_SUMMARY = "committee_summary"
    INDIVIDUAL_CONTRIBUTIONS = "indiv"
    COMMITTEE_CONTRIBUTIONS = "pas2"
    OPERATING_EXPENDITURES = "oppexp"
    INDEPENDENT_EXPENDITURES = "independent_expenditure"
    LOANS = "loans"
    LOBBYIST_BUNDLED = "lobbyist_bundle"
    LEADERSHIP_PACS = "leadership"
    CANDIDATE_COMMITTEE_LINKAGES = "ccl"
    HOUSE_SENATE_CAMPAIGNS = "webl"
    ALL_CANDIDATES = "weball"


@dataclass
class BulkFile:
    name: str
    url_template: str
    description: str
    data_type: BulkDataType
    cycle_years: str


@dataclass
class DownloadProgress:
    file_name: str
    bytes_downloaded: int
    total_bytes: int
    records_processed: int
    status: str


BASE_URL = "https://www.fec.gov/files/bulk-downloads"

AVAILABLE_FILES = {
    BulkDataType.CANDIDATES: BulkFile(
        name="candidate_master",
        url_template=f"{BASE_URL}/CYCLE/cnCYCLE2.zip",
        description="All candidates who registered with FEC",
        data_type=BulkDataType.CANDIDATES,
        cycle_years="1979-2026",
    ),
    BulkDataType.COMMITTEES: BulkFile(
        name="committee_master",
        url_template=f"{BASE_URL}/CYCLE/cmCYCLE2.zip",
        description="All committees registered with FEC",
        data_type=BulkDataType.COMMITTEES,
        cycle_years="1979-2026",
    ),
    BulkDataType.INDIVIDUAL_CONTRIBUTIONS: BulkFile(
        name="individual_contributions",
        url_template=f"{BASE_URL}/CYCLE/indivCYCLE2.zip",
        description="Individual contributions to committees",
        data_type=BulkDataType.INDIVIDUAL_CONTRIBUTIONS,
        cycle_years="1979-2026",
    ),
    BulkDataType.COMMITTEE_CONTRIBUTIONS: BulkFile(
        name="committee_contributions",
        url_template=f"{BASE_URL}/CYCLE/pas2CYCLE2.zip",
        description="PAC/party contributions to candidates",
        data_type=BulkDataType.COMMITTEE_CONTRIBUTIONS,
        cycle_years="1979-2026",
    ),
    BulkDataType.OPERATING_EXPENDITURES: BulkFile(
        name="operating_expenditures",
        url_template=f"{BASE_URL}/CYCLE/oppexpCYCLE2.zip",
        description="Campaign operating expenditures",
        data_type=BulkDataType.OPERATING_EXPENDITURES,
        cycle_years="1979-2026",
    ),
    BulkDataType.INDEPENDENT_EXPENDITURES: BulkFile(
        name="independent_expenditures",
        url_template=f"{BASE_URL}/CYCLE/independent_expenditureCYCLE2.csv",
        description="Super PAC independent expenditures",
        data_type=BulkDataType.INDEPENDENT_EXPENDITURES,
        cycle_years="2009-2026",
    ),
    BulkDataType.CANDIDATE_SUMMARY: BulkFile(
        name="candidate_summary",
        url_template=f"{BASE_URL}/CYCLE/candidate_summaryCYCLE2.zip",
        description="Candidate financial summaries",
        data_type=BulkDataType.CANDIDATE_SUMMARY,
        cycle_years="2009-2026",
    ),
    BulkDataType.COMMITTEE_SUMMARY: BulkFile(
        name="committee_summary",
        url_template=f"{BASE_URL}/CYCLE/webkCYCLE2.zip",
        description="PAC and party committee summaries",
        data_type=BulkDataType.COMMITTEE_SUMMARY,
        cycle_years="1997-2026",
    ),
    BulkDataType.LOANS: BulkFile(
        name="loans",
        url_template=f"{BASE_URL}/CYCLE/loansCYCLE2.zip",
        description="Loans owed by/to committees",
        data_type=BulkDataType.LOANS,
        cycle_years="1979-2026",
    ),
    BulkDataType.CANDIDATE_COMMITTEE_LINKAGES: BulkFile(
        name="candidate_committee_linkages",
        url_template=f"{BASE_URL}/CYCLE/cclCYCLE2.zip",
        description="Candidate to committee linkages",
        data_type=BulkDataType.CANDIDATE_COMMITTEE_LINKAGES,
        cycle_years="1997-2026",
    ),
    BulkDataType.HOUSE_SENATE_CAMPAIGNS: BulkFile(
        name="house_senate_campaigns",
        url_template=f"{BASE_URL}/CYCLE/weblCYCLE2.zip",
        description="House and Senate campaign data",
        data_type=BulkDataType.HOUSE_SENATE_CAMPAIGNS,
        cycle_years="1997-2026",
    ),
}


class FECBulkDataClient:
    def __init__(
        self,
        data_dir: str = "./data/fec_bulk",
        progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
    ):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.progress_callback = progress_callback
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "GovAnalysis/1.0"})

    def _get_cycle_from_year(self, year: int) -> tuple:
        if year % 2 == 0:
            cycle = year
        else:
            cycle = year + 1
        cycle_2 = f"{(cycle % 100):02d}"
        return cycle, cycle_2

    def _get_url_for_type(
        self, data_type: BulkDataType, cycle: Optional[int] = None, year: Optional[int] = None
    ) -> str:
        if data_type == BulkDataType.INDEPENDENT_EXPENDITURES:
            if year:
                cycle, cycle_2 = self._get_cycle_from_year(year)
            elif cycle:
                cycle_2 = f"{(cycle % 100):02d}"
            else:
                cycle, cycle_2 = 2026, "26"
            filename = f"independent_expenditure_{cycle_2}.csv"
            return f"{BASE_URL}/{cycle}/{filename}"

        if data_type not in AVAILABLE_FILES:
            raise ValueError(f"Unknown data type: {data_type}")

        bulk_file = AVAILABLE_FILES[data_type]

        if year:
            cycle, cycle_2 = self._get_cycle_from_year(year)
        elif cycle:
            cycle_2 = f"{(cycle % 100):02d}"
        else:
            cycle, cycle_2 = 2026, "26"

        url = bulk_file.url_template.replace("CYCLE2", cycle_2).replace("CYCLE", str(cycle))
        return url

    async def get_available_cycles(self, data_type: BulkDataType) -> List[int]:
        cycles = []
        for year in range(1979, 2027, 2):
            cycle, cycle_2 = self._get_cycle_from_year(year)
            url = self._get_url_for_type(data_type, cycle=cycle)

            try:
                response = self._session.head(url, timeout=10, allow_redirects=True)
                if response.status_code == 200:
                    cycles.append(cycle)
            except requests.RequestException:
                continue

        return cycles

    def download_file(
        self, url: str, dest_path: Optional[Path] = None, chunk_size: int = 8192
    ) -> Path:
        file_name = url.split("/")[-1]

        if dest_path is None:
            dest_path = self.data_dir / file_name

        self._log(f"Downloading {file_name}...")

        try:
            response = self._session.get(url, stream=True, timeout=60)
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))

            with open(dest_path, "wb") as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

                        if self.progress_callback and total_size:
                            self.progress_callback(
                                DownloadProgress(
                                    file_name=file_name,
                                    bytes_downloaded=downloaded,
                                    total_bytes=total_size,
                                    records_processed=0,
                                    status="downloading",
                                )
                            )

            self._log(f"Downloaded {file_name} ({downloaded:,} bytes)")
            return dest_path

        except requests.RequestException as e:
            raise ConnectionError(f"Failed to download {url}: {e}")

    def download_cycle_data(
        self, data_type: BulkDataType, year: int = 2024, force: bool = False
    ) -> List[Path]:
        cycle, _ = self._get_cycle_from_year(year)
        url = self._get_url_for_type(data_type, cycle=cycle)

        file_name = url.split("/")[-1]
        dest_path = self.data_dir / file_name

        if dest_path.exists() and not force:
            self._log(f"File already exists: {dest_path}")
            return [dest_path]

        downloaded = self.download_file(url, dest_path)
        return [downloaded]

    def extract_zip(self, zip_path: Path) -> List[Path]:
        extracted_files = []

        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.namelist():
                if member.endswith("/"):
                    continue

                extract_path = self.data_dir / "extracted" / member
                extract_path.parent.mkdir(parents=True, exist_ok=True)

                zf.extract(member, self.data_dir / "extracted")
                extracted_files.append(extract_path)

        self._log(f"Extracted {len(extracted_files)} files from {zip_path.name}")
        return extracted_files

    def parse_csv(
        self,
        csv_path: Path,
        batch_size: int = 1000,
        max_records: Optional[int] = None,
        encoding: str = "utf-8",
    ) -> Iterator[List[Dict[str, Any]]]:
        with open(csv_path, "r", encoding=encoding, errors="replace") as f:
            reader = csv.DictReader(f)

            batch = []
            total_processed = 0

            for row in reader:
                cleaned_row = {str(k).strip(): str(v).strip() if v else "" for k, v in row.items()}
                batch.append(cleaned_row)

                if len(batch) >= batch_size:
                    yield batch
                    total_processed += len(batch)

                    if self.progress_callback:
                        self.progress_callback(
                            DownloadProgress(
                                file_name=csv_path.name,
                                bytes_downloaded=0,
                                total_bytes=0,
                                records_processed=total_processed,
                                status="processing",
                            )
                        )

                    if max_records and total_processed >= max_records:
                        return

                    batch = []

            if batch:
                yield batch

    def stream_csv(
        self, csv_path: Path, max_records: Optional[int] = None, encoding: str = "utf-8"
    ) -> Iterator[Dict[str, Any]]:
        with open(csv_path, "r", encoding=encoding, errors="replace") as f:
            reader = csv.DictReader(f)

            for i, row in enumerate(reader):
                if max_records and i >= max_records:
                    return

                yield {k.strip(): v.strip() if v else "" for k, v in row.items()}

    def download_and_parse(
        self,
        data_type: BulkDataType,
        year: int = 2024,
        batch_size: int = 1000,
        max_records: Optional[int] = None,
        extract: bool = True,
        force: bool = False,
    ) -> Iterator[List[Dict[str, Any]]]:
        files = self.download_cycle_data(data_type, year, force)

        for file_path in files:
            if extract and file_path.suffix == ".zip":
                extracted = self.extract_zip(file_path)
                for csv_file in extracted:
                    if csv_file.suffix == ".csv":
                        yield from self.parse_csv(csv_file, batch_size, max_records)
            elif file_path.suffix == ".csv":
                yield from self.parse_csv(file_path, batch_size, max_records)

    def get_file_info(self, data_type: BulkDataType) -> Optional[BulkFile]:
        return AVAILABLE_FILES.get(data_type)

    def list_downloaded_files(self) -> List[Dict[str, Any]]:
        files = []

        for f in self.data_dir.rglob("*"):
            if f.is_file():
                stat = f.stat()
                files.append(
                    {
                        "name": f.name,
                        "path": str(f),
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    }
                )

        return files

    def cleanup(self, keep_extracted: bool = False) -> None:
        for f in self.data_dir.rglob("*"):
            if f.is_file():
                f.unlink()

        if not keep_extracted:
            extracted = self.data_dir / "extracted"
            if extracted.exists():
                import shutil

                shutil.rmtree(extracted)

    def _log(self, message: str):
        logger.info(message)
        if self.progress_callback:
            self.progress_callback(
                DownloadProgress(
                    file_name="",
                    bytes_downloaded=0,
                    total_bytes=0,
                    records_processed=0,
                    status=message,
                )
            )


def get_cycles_for_year(year: int) -> List[int]:
    current_year = datetime.now().year
    cycles = []

    for cycle_start in range(1979, current_year + 2, 2):
        if cycle_start <= year <= cycle_start + 1:
            cycles.append(cycle_start)

    return cycles if cycles else [current_year + (1 if current_year % 2 else 0)]


def get_current_cycle() -> int:
    now = datetime.now()
    if now.month >= 11:
        return now.year + 1
    return now.year + (1 if now.year % 2 else 0)
