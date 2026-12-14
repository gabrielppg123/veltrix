"""Tabela de processamentos."""
import sqlalchemy as sa
from alembic import op

revision = '0001_processamento'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('processamento',
        sa.Column('id', sa.Text(), primary_key=True),
        sa.Column('entrada', sa.Text(), nullable=False),
        sa.Column('fonte', sa.Text(), nullable=False, server_default='manual'),
        sa.Column('estado', sa.Text(), nullable=False),
        sa.Column('tentativas', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('duplicatas', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('resultado', sa.Text()), sa.Column('erro', sa.Text()))


def downgrade():
    op.drop_table('processamento')
