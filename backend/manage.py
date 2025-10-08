"""Management script for backend tasks."""
import os
import sys

from backend import db


def create_tables():
    if not os.getenv('DATABASE_URL'):
        print('DATABASE_URL not set; cannot create tables')
        return
    db.create_tables()
    print('Tables created')


def migrate():
    """Run alembic migrations (requires DATABASE_URL)."""
    if not os.getenv('DATABASE_URL'):
        print('DATABASE_URL not set; cannot run migrations')
        return
    import subprocess
    subprocess.check_call(['alembic', 'upgrade', 'head'])


def seed_region():
    """Insert a sample polygon region (requires DATABASE_URL)."""
    if not os.getenv('DATABASE_URL'):
        print('DATABASE_URL not set; cannot seed')
        return
    from sqlalchemy import text
    from backend import db
    s = db.get_session()
    try:
        s.execute(text("INSERT INTO regions (name, geom) VALUES ('sample-region', ST_GeomFromText('POLYGON((0 20, 0.1 20, 0.1 20.1, 0 20.1, 0 20))', 4326)) ON CONFLICT (name) DO NOTHING;"))
        s.commit()
        print('Seeded sample-region')
    except Exception as e:
        print('Seed failed', e)



if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else None
    if cmd == 'create_tables':
        create_tables()
    elif cmd == 'migrate':
        migrate()
    else:
        print('Usage: manage.py create_tables')
