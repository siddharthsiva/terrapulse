"""create regions table with postgis

Revision ID: 0001_create_regions
Revises: 
Create Date: 2025-10-07
"""
from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry

# revision identifiers, used by Alembic.
revision = '0001_create_regions'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # enable PostGIS extension
    op.execute('CREATE EXTENSION IF NOT EXISTS postgis')
    op.create_table(
        'regions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.Text(), unique=True, nullable=False),
        sa.Column('geom', Geometry('POLYGON', srid=4326), nullable=True),
    )


def downgrade():
    op.drop_table('regions')
    op.execute('DROP EXTENSION IF EXISTS postgis')
