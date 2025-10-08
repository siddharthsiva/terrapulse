"""add regions geometry

Revision ID: 0002_add_regions_geom
Revises: 0001_create_regions
Create Date: 2025-10-07
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0002_add_regions_geom'
down_revision = '0001_create_regions'
branch_labels = None
depends_on = None


def upgrade():
    # add geom column to regions table (if not exists) and seed a sample polygon
    try:
        op.add_column('regions', sa.Column('geom', sa.types.UserDefinedType(), nullable=True))
    except Exception:
        # if column exists or table was created differently, ignore
        pass
    # seed a sample polygon (a tiny square near lat 20 lon 0)
    op.execute("INSERT INTO regions (name, geom) VALUES ('sample-region', ST_GeomFromText('POLYGON((0 20, 0.1 20, 0.1 20.1, 0 20.1, 0 20))', 4326)) ON CONFLICT (name) DO NOTHING")


def downgrade():
    op.execute("DELETE FROM regions WHERE name='sample-region'")
    op.drop_table('regions')
