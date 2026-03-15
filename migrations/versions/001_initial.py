"""Initial migration - create all tables

Revision ID: 001_initial
Revises:
Create Date: 2026-03-15

"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "states",
        sa.Column("code", sa.String(2), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("region", sa.String(20)),
        sa.Column("division", sa.String(20)),
    )

    op.create_table(
        "members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gov_track_id", sa.String(20), unique=True, index=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("middle_name", sa.String(100)),
        sa.Column("suffix", sa.String(20)),
        sa.Column("nickname", sa.String(100)),
        sa.Column("chamber", sa.Enum("HOUSE", "SENATE", name="chamber"), nullable=False),
        sa.Column("state", sa.String(2), nullable=False),
        sa.Column("district", sa.Integer()),
        sa.Column("party", sa.Enum("REPUBLICAN", "DEMOCRAT", "INDEPENDENT", "OTHER", name="party")),
        sa.Column("office_address", sa.String(500)),
        sa.Column("phone", sa.String(20)),
        sa.Column("website", sa.String(500)),
        sa.Column("email", sa.String(200)),
        sa.Column("birth_date", sa.Date()),
        sa.Column("birth_year", sa.Integer()),
        sa.Column("google_entity_id", sa.String(100)),
        sa.Column("wikidata_id", sa.String(50)),
        sa.Column("twitter_id", sa.String(50)),
        sa.Column("instagram_id", sa.String(50)),
        sa.Column("youtube_id", sa.String(50)),
        sa.Column("facebook", sa.String(100)),
        sa.Column("os_id", sa.String(50)),
        sa.Column("cid", sa.String(50)),
        sa.Column("in_office", sa.Boolean(), default=True),
        sa.Column("current_term_start", sa.Date()),
        sa.Column("current_term_end", sa.Date()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()
        ),
    )
    op.create_index("ix_member_name_state", "members", ["last_name", "first_name", "state"])
    op.create_index("ix_member_chamber_state", "members", ["chamber", "state"])

    op.create_table(
        "committees",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fec_id", sa.String(20), unique=True, index=True),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("designation", sa.String(10)),
        sa.Column("committee_type", sa.String(10)),
        sa.Column("party", sa.String(3)),
        sa.Column("state", sa.String(2)),
        sa.Column("city", sa.String(100)),
        sa.Column("zip_code", sa.String(20)),
        sa.Column("organization_type", sa.String(50)),
        sa.Column("candidate_id", sa.Integer(), sa.ForeignKey("members.id")),
        sa.Column("total_receipts", sa.Numeric(15, 2)),
        sa.Column("total_disbursements", sa.Numeric(15, 2)),
        sa.Column("cash_on_hand", sa.Numeric(15, 2)),
        sa.Column("debts", sa.Numeric(15, 2)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()
        ),
    )

    op.create_table(
        "stock_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("members.id"), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("filed_date", sa.Date(), nullable=False),
        sa.Column("ticker", sa.String(10), index=True),
        sa.Column("security_name", sa.String(500)),
        sa.Column("security_type", sa.String(50)),
        sa.Column(
            "transaction_type",
            sa.Enum("BUY", "SELL", "EXCHANGE", "GRANT", "OTHER", name="transactiontype"),
            nullable=False,
        ),
        sa.Column("amount_lower", sa.Numeric(15, 2)),
        sa.Column("amount_upper", sa.Numeric(15, 2)),
        sa.Column("amount_estimated", sa.Numeric(15, 2)),
        sa.Column("owner", sa.String(20)),
        sa.Column("asset_description", sa.String(1000)),
        sa.Column("source_url", sa.String(1000)),
        sa.Column("source", sa.String(100)),
        sa.Column("cap_gains_2024", sa.Numeric(15, 2)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()
        ),
    )
    op.create_index(
        "ix_transaction_member_date", "stock_transactions", ["member_id", "transaction_date"]
    )
    op.create_index(
        "ix_transaction_ticker_date", "stock_transactions", ["ticker", "transaction_date"]
    )

    op.create_table(
        "financial_disclosures",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("members.id"), nullable=False),
        sa.Column("filing_type", sa.String(100)),
        sa.Column("filing_year", sa.Integer(), nullable=False),
        sa.Column("filed_date", sa.Date()),
        sa.Column("document_url", sa.String(1000)),
        sa.Column("pdf_url", sa.String(1000)),
        sa.Column("raw_data", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()
        ),
    )
    op.create_index(
        "ix_disclosure_member_year", "financial_disclosures", ["member_id", "filing_year"]
    )

    op.create_table(
        "disclosure_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "disclosure_id", sa.Integer(), sa.ForeignKey("financial_disclosures.id"), nullable=False
        ),
        sa.Column("asset_name", sa.String(500)),
        sa.Column("asset_type", sa.String(100)),
        sa.Column("value_lower", sa.String(20)),
        sa.Column("value_upper", sa.String(20)),
        sa.Column("value_estimated", sa.String(20)),
        sa.Column("value_code", sa.String(5)),
        sa.Column("income_lower", sa.String(20)),
        sa.Column("income_upper", sa.String(20)),
        sa.Column("income_code", sa.String(5)),
        sa.Column("comments", sa.String(1000)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "disclosure_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "disclosure_id", sa.Integer(), sa.ForeignKey("financial_disclosures.id"), nullable=False
        ),
        sa.Column("description", sa.String(1000)),
        sa.Column("transaction_type", sa.String(50)),
        sa.Column("date", sa.Date()),
        sa.Column("ticker", sa.String(10)),
        sa.Column("amount_lower", sa.String(20)),
        sa.Column("amount_upper", sa.String(20)),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "donations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("members.id")),
        sa.Column("committee_id", sa.Integer(), sa.ForeignKey("committees.id")),
        sa.Column("donor_id", sa.Integer(), sa.ForeignKey("members.id")),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("recipient_name", sa.String(200)),
        sa.Column("donor_name", sa.String(200)),
        sa.Column("donation_date", sa.Date()),
        sa.Column("filing_date", sa.Date()),
        sa.Column("contribution_type", sa.String(50)),
        sa.Column("contribution_for", sa.String(200)),
        sa.Column("employer", sa.String(200)),
        sa.Column("occupation", sa.String(200)),
        sa.Column("city", sa.String(100)),
        sa.Column("state", sa.String(2)),
        sa.Column("zip_code", sa.String(20)),
        sa.Column("is_individual", sa.Boolean(), default=True),
        sa.Column("is_pac", sa.Boolean(), default=False),
        sa.Column("is_party", sa.Boolean(), default=False),
        sa.Column("is_super_pac", sa.Boolean(), default=False),
        sa.Column("filing_id", sa.String(50)),
        sa.Column("transaction_id", sa.String(50)),
        sa.Column("raw_data", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_donation_member_date", "donations", ["member_id", "donation_date"])
    op.create_index("ix_donation_committee_date", "donations", ["committee_id", "donation_date"])
    op.create_index("ix_donation_amount", "donations", ["amount"])

    op.create_table(
        "congress_committees",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gov_track_id", sa.String(20), unique=True, index=True),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("chamber", sa.String(10)),
        sa.Column("committee_type", sa.String(50)),
        sa.Column("subcommittee", sa.Boolean(), default=False),
        sa.Column("parent_committee_id", sa.Integer(), sa.ForeignKey("congress_committees.id")),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()
        ),
    )

    op.create_table(
        "committee_memberships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "committee_id", sa.Integer(), sa.ForeignKey("congress_committees.id"), nullable=False
        ),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("members.id"), nullable=False),
        sa.Column("role", sa.String(50)),
        sa.Column("start_date", sa.Date()),
        sa.Column("end_date", sa.Date()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "entity_relationships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_type", sa.String(50), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("target_type", sa.String(50), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column("relationship_type", sa.String(100), nullable=False),
        sa.Column("properties", postgresql.JSONB),
        sa.Column("confidence", sa.Float(), default=1.0),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index("ix_entity_rel_source", "entity_relationships", ["source_type", "source_id"])
    op.create_index("ix_entity_rel_target", "entity_relationships", ["target_type", "target_id"])
    op.create_index("ix_entity_rel_type", "entity_relationships", ["relationship_type"])

    op.create_table(
        "data_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_name", sa.String(100), nullable=False, unique=True),
        sa.Column("source_type", sa.String(50)),
        sa.Column("api_endpoint", sa.String(500)),
        sa.Column("api_key_env_var", sa.String(100)),
        sa.Column("last_sync", sa.DateTime()),
        sa.Column("record_count", sa.Integer(), default=0),
        sa.Column("config", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()
        ),
    )


def downgrade() -> None:
    op.drop_table("data_sources")
    op.drop_table("entity_relationships")
    op.drop_table("committee_memberships")
    op.drop_table("congress_committees")
    op.drop_table("donations")
    op.drop_table("disclosure_transactions")
    op.drop_table("disclosure_assets")
    op.drop_table("financial_disclosures")
    op.drop_table("stock_transactions")
    op.drop_table("committees")
    op.drop_table("members")
    op.drop_table("states")

    op.execute("DROP TYPE IF EXISTS transactiontype")
    op.execute("DROP TYPE IF EXISTS party")
    op.execute("DROP TYPE IF EXISTS chamber")
