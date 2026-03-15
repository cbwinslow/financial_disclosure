from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Optional
from datetime import datetime

from gov_analysis.models.member import Member, State, Chamber, Party
from gov_analysis.models.transaction import StockTransaction, TransactionType
from gov_analysis.models.disclosure import (
    FinancialDisclosure,
    DisclosureAsset,
    DisclosureTransaction,
)
from gov_analysis.models.donation import Donation, Committee as FECCommittee
from gov_analysis.models.committee import Committee as CongressCommittee, CommitteeMembership
from gov_analysis.models.relationship import EntityRelationship
from gov_analysis.models.datasource import DataSource
from gov_analysis.mcp.clients import PoliticianTrade


class MemberIngestionService:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create_member(
        self,
        first_name: str,
        last_name: str,
        chamber: Chamber,
        state: str,
        party: Optional[Party] = None,
        district: Optional[int] = None,
        **kwargs,
    ) -> Member:
        existing = (
            self.db.query(Member)
            .filter(
                and_(
                    Member.first_name == first_name,
                    Member.last_name == last_name,
                    Member.state == state,
                    Member.chamber == chamber,
                )
            )
            .first()
        )

        if existing:
            for key, value in kwargs.items():
                if hasattr(existing, key) and value:
                    setattr(existing, key, value)
            existing.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(existing)
            return existing

        member = Member(
            first_name=first_name,
            last_name=last_name,
            chamber=chamber,
            state=state,
            party=party,
            district=district,
            **kwargs,
        )
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def find_member_by_name(self, name: str) -> Optional[Member]:
        parts = name.strip().split()
        if len(parts) >= 2:
            last_name = parts[-1]
            first_name = " ".join(parts[:-1])
            return (
                self.db.query(Member)
                .filter(
                    and_(
                        Member.first_name.ilike(f"%{first_name}%"),
                        Member.last_name.ilike(f"%{last_name}%"),
                    )
                )
                .first()
            )
        return None

    def get_or_create_state(self, code: str, name: str) -> State:
        state = self.db.query(State).filter(State.code == code).first()
        if not state:
            state = State(code=code, name=name)
            self.db.add(state)
            self.db.commit()
            self.db.refresh(state)
        return state

    def sync_members_from_api(self, members_data: List[dict]) -> int:
        count = 0
        for data in members_data:
            chamber = Chamber.HOUSE if data.get("office", "").lower() == "h" else Chamber.SENATE

            party_map = {"R": Party.REPUBLICAN, "D": Party.DEMOCRAT, "I": Party.INDEPENDENT}
            party = party_map.get(data.get("party", ""), Party.OTHER)

            try:
                self.get_or_create_member(
                    first_name=data.get("name", "").split()[0],
                    last_name=" ".join(data.get("name", "").split()[1:]),
                    chamber=chamber,
                    state=data.get("state", ""),
                    party=party,
                    district=data.get("district"),
                    gov_track_id=data.get("govtrack_id"),
                    os_id=data.get("osid"),
                    cid=data.get("cid"),
                    in_office=data.get("in_office", True),
                )
                count += 1
            except Exception as e:
                print(f"Error syncing member {data.get('name')}: {e}")

        return count


class TransactionIngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.member_service = MemberIngestionService(db)

    def get_or_create_transaction(self, member_id: int, trade_data: dict) -> StockTransaction:
        transaction_date = trade_data.get("transaction_date")
        ticker = trade_data.get("ticker", "")

        existing = (
            self.db.query(StockTransaction)
            .filter(
                and_(
                    StockTransaction.member_id == member_id,
                    StockTransaction.ticker == ticker,
                    StockTransaction.transaction_date == transaction_date,
                    StockTransaction.transaction_type == trade_data.get("transaction_type"),
                )
            )
            .first()
        )

        if existing:
            for key, value in trade_data.items():
                if hasattr(existing, key) and value:
                    setattr(existing, key, value)
            existing.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(existing)
            return existing

        transaction = StockTransaction(
            member_id=member_id,
            transaction_date=transaction_date,
            filed_date=trade_data.get("filed_date"),
            ticker=ticker,
            security_name=trade_data.get("security_name"),
            security_type=trade_data.get("security_type"),
            transaction_type=trade_data.get("transaction_type"),
            amount_lower=trade_data.get("amount_lower"),
            amount_upper=trade_data.get("amount_upper"),
            amount_estimated=trade_data.get("amount_estimated"),
            owner=trade_data.get("owner"),
            asset_description=trade_data.get("asset_description"),
            source_url=trade_data.get("source_url"),
            source=trade_data.get("source", "capitol_trades"),
        )

        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    def sync_trades(self, trades: List[PoliticianTrade]) -> int:
        count = 0
        for trade in trades:
            member = self.member_service.find_member_by_name(trade.politician)
            if not member:
                chamber = Chamber.HOUSE if trade.chamber.lower() == "house" else Chamber.SENATE
                party_map = {"R": Party.REPUBLICAN, "D": Party.DEMOCRAT, "I": Party.INDEPENDENT}
                party = party_map.get(trade.party, Party.OTHER)

                member = self.member_service.get_or_create_member(
                    first_name=trade.politician.split()[0],
                    last_name=" ".join(trade.politician.split()[1:]),
                    chamber=chamber,
                    state=trade.state,
                    party=party,
                )

            trans_type_map = {
                "buy": TransactionType.BUY,
                "sell": TransactionType.SELL,
                "exchange": TransactionType.EXCHANGE,
                "grant": TransactionType.GRANT,
            }
            transaction_type = trans_type_map.get(
                trade.transaction_type.lower(), TransactionType.OTHER
            )

            try:
                self.get_or_create_transaction(
                    member_id=member.id,
                    trade_data={
                        "transaction_date": trade.transaction_date,
                        "filed_date": trade.filed_date,
                        "ticker": trade.ticker,
                        "security_name": trade.security_name,
                        "transaction_type": transaction_type,
                        "amount_lower": trade.amount_lower,
                        "amount_upper": trade.amount_upper,
                        "owner": trade.owner,
                        "source_url": trade.url,
                    },
                )
                count += 1
            except Exception as e:
                print(f"Error syncing trade for {trade.politician}: {e}")

        return count


class DonationIngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.member_service = MemberIngestionService(db)

    def get_or_create_committee(self, fec_id: str, name: str) -> FECCommittee:
        committee = self.db.query(FECCommittee).filter(FECCommittee.fec_id == fec_id).first()

        if not committee:
            committee = FECCommittee(fec_id=fec_id, name=name)
            self.db.add(committee)
            self.db.commit()
            self.db.refresh(committee)

        return committee

    def sync_donations(self, contributions: List[dict]) -> int:
        count = 0
        for contrib in contributions:
            try:
                member_id = None
                if contrib.get("candidate_id"):
                    member = (
                        self.db.query(Member).filter(Member.cid == contrib["candidate_id"]).first()
                    )
                    if member:
                        member_id = member.id

                committee_id = None
                if contrib.get("committee_id"):
                    committee = self.get_or_create_committee(
                        contrib["committee_id"], contrib.get("committee_name", "Unknown")
                    )
                    committee_id = committee.id

                donation = Donation(
                    member_id=member_id,
                    committee_id=committee_id,
                    amount=contrib.get("contribution_amount", 0),
                    recipient_name=contrib.get("recipient_name"),
                    donor_name=contrib.get("contributor_name"),
                    donation_date=self._parse_date(contrib.get("contribution_date")),
                    filing_date=self._parse_date(contrib.get("filing_date")),
                    contribution_type=contrib.get("contribution_type"),
                    contribution_for=contrib.get("contribution_for"),
                    employer=contrib.get("contributor_employer"),
                    occupation=contrib.get("contributor_occupation"),
                    city=contrib.get("contributor_city"),
                    state=contrib.get("contributor_state"),
                    zip_code=contrib.get("contributor_zip"),
                    is_individual=contrib.get("entity_type") == "IND",
                    is_pac=contrib.get("entity_type") == "PAC",
                    filing_id=contrib.get("filing_id"),
                    transaction_id=contrib.get("transaction_id"),
                    raw_data=contrib,
                )

                self.db.add(donation)
                self.db.commit()
                count += 1
            except Exception as e:
                print(f"Error syncing donation: {e}")
                self.db.rollback()

        return count

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return None


class DisclosureIngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.member_service = MemberIngestionService(db)

    def sync_disclosure(self, member_id: int, filing_data: dict) -> FinancialDisclosure:
        existing = (
            self.db.query(FinancialDisclosure)
            .filter(
                and_(
                    FinancialDisclosure.member_id == member_id,
                    FinancialDisclosure.filing_year == filing_data.get("filing_year"),
                    FinancialDisclosure.filing_type == filing_data.get("filing_type"),
                )
            )
            .first()
        )

        if existing:
            existing.raw_data = filing_data
            existing.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(existing)
            return existing

        disclosure = FinancialDisclosure(
            member_id=member_id,
            filing_type=filing_data.get("filing_type"),
            filing_year=filing_data.get("filing_year"),
            filed_date=self._parse_date(filing_data.get("filed_date")),
            document_url=filing_data.get("document_url"),
            pdf_url=filing_data.get("pdf_url"),
            raw_data=filing_data,
        )

        self.db.add(disclosure)
        self.db.commit()
        self.db.refresh(disclosure)

        if filing_data.get("assets"):
            self._sync_assets(disclosure.id, filing_data["assets"])

        if filing_data.get("transactions"):
            self._sync_transactions(disclosure.id, filing_data["transactions"])

        return disclosure

    def _sync_assets(self, disclosure_id: int, assets: List[dict]) -> None:
        for asset_data in assets:
            asset = DisclosureAsset(
                disclosure_id=disclosure_id,
                asset_name=asset_data.get("name"),
                asset_type=asset_data.get("type"),
                value_lower=asset_data.get("value_lower"),
                value_upper=asset_data.get("value_upper"),
                value_estimated=asset_data.get("value_estimated"),
                value_code=asset_data.get("value_code"),
                income_lower=asset_data.get("income_lower"),
                income_upper=asset_data.get("income_upper"),
                income_code=asset_data.get("income_code"),
                comments=asset_data.get("comments"),
            )
            self.db.add(asset)

        self.db.commit()

    def _sync_transactions(self, disclosure_id: int, transactions: List[dict]) -> None:
        for trans_data in transactions:
            trans = DisclosureTransaction(
                disclosure_id=disclosure_id,
                description=trans_data.get("description"),
                transaction_type=trans_data.get("type"),
                date=self._parse_date(trans_data.get("date")),
                ticker=trans_data.get("ticker"),
                amount_lower=trans_data.get("amount_lower"),
                amount_upper=trans_data.get("amount_upper"),
            )
            self.db.add(trans)

        self.db.commit()

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return None


class DataSourceService:
    def __init__(self, db: Session):
        self.db = db

    def register_source(
        self,
        source_name: str,
        source_type: str,
        api_endpoint: str,
        api_key_env_var: str,
        config: dict = None,
    ) -> DataSource:
        source = self.db.query(DataSource).filter(DataSource.source_name == source_name).first()

        if source:
            source.api_endpoint = api_endpoint
            source.source_type = source_type
            source.api_key_env_var = api_key_env_var
            source.config = config
            source.updated_at = datetime.utcnow()
        else:
            source = DataSource(
                source_name=source_name,
                source_type=source_type,
                api_endpoint=api_endpoint,
                api_key_env_var=api_key_env_var,
                config=config,
            )
            self.db.add(source)

        self.db.commit()
        self.db.refresh(source)
        return source

    def update_sync_status(self, source_name: str, record_count: int) -> None:
        source = self.db.query(DataSource).filter(DataSource.source_name == source_name).first()
        if source:
            source.last_sync = datetime.utcnow()
            source.record_count = record_count
            self.db.commit()
