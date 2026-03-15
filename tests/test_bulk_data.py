import pytest
import os
import zipfile
import csv
import io
import tempfile
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from gov_analysis.mcp.bulk_data import (
    FECBulkDataClient,
    BulkDataType,
    BulkFile,
    DownloadProgress,
    get_cycles_for_year,
    get_current_cycle,
)


class TestBulkDataTypes:
    def test_all_data_types_defined(self):
        expected_types = [
            BulkDataType.CANDIDATES,
            BulkDataType.COMMITTEES,
            BulkDataType.INDIVIDUAL_CONTRIBUTIONS,
            BulkDataType.COMMITTEE_CONTRIBUTIONS,
            BulkDataType.OPERATING_EXPENDITURES,
            BulkDataType.INDEPENDENT_EXPENDITURES,
            BulkDataType.CANDIDATE_SUMMARY,
            BulkDataType.COMMITTEE_SUMMARY,
            BulkDataType.LOANS,
            BulkDataType.CANDIDATE_COMMITTEE_LINKAGES,
            BulkDataType.HOUSE_SENATE_CAMPAIGNS,
        ]

        for dtype in expected_types:
            assert dtype is not None

    def test_data_types_are_strings(self):
        for dtype in BulkDataType:
            assert isinstance(dtype.value, str)
            assert len(dtype.value) > 0


class TestCycleCalculations:
    def test_get_cycles_for_even_year(self):
        cycles = get_cycles_for_year(2024)
        assert 2024 in cycles

    def test_get_cycles_for_odd_year(self):
        cycles = get_cycles_for_year(2023)
        assert 2024 in cycles

    def test_get_current_cycle(self):
        cycle = get_current_cycle()
        assert isinstance(cycle, int)
        assert cycle >= 2024
        assert cycle % 2 == 0

    def test_cycle_format_2026(self):
        client = FECBulkDataClient(data_dir="./test_data")
        cycle, cycle_2 = client._get_cycle_from_year(2026)
        assert cycle == 2026
        assert cycle_2 == "26"

    def test_cycle_format_2024(self):
        client = FECBulkDataClient(data_dir="./test_data")
        cycle, cycle_2 = client._get_cycle_from_year(2024)
        assert cycle == 2024
        assert cycle_2 == "24"

    def test_cycle_format_2023(self):
        client = FECBulkDataClient(data_dir="./test_data")
        cycle, cycle_2 = client._get_cycle_from_year(2023)
        assert cycle == 2024
        assert cycle_2 == "24"


class TestBulkDataClient:
    @pytest.fixture
    def temp_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def client(self, temp_dir):
        return FECBulkDataClient(data_dir=temp_dir)

    def test_client_initialization(self, client):
        assert client.data_dir.exists()
        assert client._session is not None

    def test_get_url_for_candidates(self, client):
        url = client._get_url_for_type(BulkDataType.CANDIDATES, year=2024)
        assert "cn24.zip" in url
        assert "2024" in url

    def test_get_url_for_independent_expenditures(self, client):
        url = client._get_url_for_type(BulkDataType.INDEPENDENT_EXPENDITURES, year=2024)
        assert "independent_expenditure_24.csv" in url

    def test_get_url_invalid_type(self, client):
        with pytest.raises(ValueError):
            client._get_url_for_type("invalid_type")

    def test_get_file_info(self, client):
        info = client.get_file_info(BulkDataType.CANDIDATES)
        assert isinstance(info, BulkFile)
        assert "candidate" in info.name.lower()

    def test_list_downloaded_files_empty(self, client):
        files = client.list_downloaded_files()
        assert isinstance(files, list)
        assert len(files) == 0

    def test_progress_callback(self, temp_dir):
        callback = Mock()
        client = FECBulkDataClient(data_dir=temp_dir, progress_callback=callback)

        progress = DownloadProgress(
            file_name="test.csv",
            bytes_downloaded=100,
            total_bytes=1000,
            records_processed=10,
            status="downloading",
        )

        assert progress.file_name == "test.csv"
        assert progress.bytes_downloaded == 100


class TestCSVParsing:
    @pytest.fixture
    def temp_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def sample_csv(self, temp_dir):
        csv_path = Path(temp_dir) / "test.csv"

        data = "CAND_ID,CAND_NAME,CAND_OFFICE,CAND_STATE,CAND_PARTY\nH0CA12345,Test Candidate,H,CA,D\nS0NY12345,Test Senator,S,NY,R\n"

        csv_path.write_text(data)
        return csv_path

    @pytest.fixture
    def sample_zip(self, temp_dir, sample_csv):
        zip_path = Path(temp_dir) / "test.zip"

        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.write(sample_csv, arcname="test.csv")

        return zip_path

    def test_parse_csv(self, client, sample_csv):
        batches = list(client.parse_csv(sample_csv, batch_size=10))

        assert len(batches) == 1
        assert len(batches[0]) == 2

        assert batches[0][0]["CAND_NAME"] == "Test Candidate"
        assert batches[0][0]["CAND_OFFICE"] == "H"

    def test_stream_csv(self, client, sample_csv):
        records = list(client.stream_csv(sample_csv))

        assert len(records) == 2
        assert records[0]["CAND_NAME"] == "Test Candidate"
        assert records[1]["CAND_NAME"] == "Test Senator"

    def test_parse_csv_with_limit(self, client, sample_csv):
        batches = list(client.parse_csv(sample_csv, batch_size=10, max_records=1))

        assert len(batches[0]) == 1

    def test_extract_zip(self, client, sample_zip):
        extracted = client.extract_zip(sample_zip)

        assert len(extracted) == 1
        assert extracted[0].name == "test.csv"
        assert extracted[0].exists()

    def test_cleanup(self, temp_dir):
        client = FECBulkDataClient(data_dir=temp_dir)

        test_file = Path(temp_dir) / "test.txt"
        test_file.write_text("test")

        assert test_file.exists()

        client.cleanup()

        assert not test_file.exists()


class TestDownloadProgress:
    def test_progress_creation(self):
        progress = DownloadProgress(
            file_name="test.csv",
            bytes_downloaded=500,
            total_bytes=1000,
            records_processed=50,
            status="downloading",
        )

        assert progress.file_name == "test.csv"
        assert progress.bytes_downloaded == 500
        assert progress.total_bytes == 1000
        assert progress.records_processed == 50
        assert progress.status == "downloading"

    def test_progress_status_values(self):
        for status in ["downloading", "processing", "complete", "error"]:
            progress = DownloadProgress(
                file_name="test.csv",
                bytes_downloaded=0,
                total_bytes=0,
                records_processed=0,
                status=status,
            )
            assert progress.status == status


class TestBulkFile:
    def test_bulk_file_creation(self):
        bulk_file = BulkFile(
            name="test_file",
            url="https://example.com/test.zip",
            description="Test description",
            data_type=BulkDataType.CANDIDATES,
            cycle_years="2024",
        )

        assert bulk_file.name == "test_file"
        assert bulk_file.url == "https://example.com/test.zip"
        assert bulk_file.data_type == BulkDataType.CANDIDATES


class TestURLGeneration:
    @pytest.fixture
    def client(self, temp_dir):
        return FECBulkDataClient(data_dir=temp_dir)

    def test_candidate_master_url(self, client):
        url = client._get_url_for_type(BulkDataType.CANDIDATES, year=2024)
        assert "cn24.zip" in url

    def test_committee_master_url(self, client):
        url = client._get_url_for_type(BulkDataType.COMMITTEES, year=2024)
        assert "cm24.zip" in url

    def test_individual_contributions_url(self, client):
        url = client._get_url_for_type(BulkDataType.INDIVIDUAL_CONTRIBUTIONS, year=2024)
        assert "indiv24.zip" in url

    def test_committee_contributions_url(self, client):
        url = client._get_url_for_type(BulkDataType.COMMITTEE_CONTRIBUTIONS, year=2024)
        assert "pas224.zip" in url

    def test_operating_expenditures_url(self, client):
        url = client._get_url_for_type(BulkDataType.OPERATING_EXPENDITURES, year=2024)
        assert "oppexp24.zip" in url

    def test_candidate_summary_url(self, client):
        url = client._get_url_for_type(BulkDataType.CANDIDATE_SUMMARY, year=2024)
        assert "candidate_summary_24.zip" in url

    def test_committee_summary_url(self, client):
        url = client._get_url_for_type(BulkDataType.COMMITTEE_SUMMARY, year=2024)
        assert "webk24.zip" in url

    def test_loans_url(self, client):
        url = client._get_url_for_type(BulkDataType.LOANS, year=2024)
        assert "loans24.zip" in url

    def test_ccl_url(self, client):
        url = client._get_url_for_type(BulkDataType.CANDIDATE_COMMITTEE_LINKAGES, year=2024)
        assert "ccl24.zip" in url

    def test_webl_url(self, client):
        url = client._get_url_for_type(BulkDataType.HOUSE_SENATE_CAMPAIGNS, year=2024)
        assert "webl24.zip" in url


class TestEdgeCases:
    @pytest.fixture
    def client(self, temp_dir):
        return FECBulkDataClient(data_dir=temp_dir)

    def test_nonexistent_file_parsing(self, client):
        fake_path = Path("/nonexistent/file.csv")

        with pytest.raises(FileNotFoundError):
            list(client.parse_csv(fake_path))

    def test_empty_csv(self, temp_dir, client):
        csv_path = Path(temp_dir) / "empty.csv"
        csv_path.write_text("COL1,COL2\n")

        batches = list(client.parse_csv(csv_path))
        assert len(batches) == 1
        assert len(batches[0]) == 0

    def test_csv_with_special_characters(self, temp_dir, client):
        csv_path = Path(temp_dir) / "special.csv"

        data = 'NAME,DESCRIPTION\nTest,"String with quotes"\nTest2,Multi\nline\ntext\n'
        csv_path.write_text(data)

        records = list(client.stream_csv(csv_path))
        assert len(records) == 2


class TestIntegration:
    def test_session_has_user_agent(self):
        client = FECBulkDataClient(data_dir="./test_data")
        assert "User-Agent" in client._session.headers
        assert "GovAnalysis" in client._session.headers["User-Agent"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
