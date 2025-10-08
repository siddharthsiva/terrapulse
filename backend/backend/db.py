"""Database helpers for TerraPulse backend."""
import os
from sqlalchemy import create_engine, Column, Integer, Text
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.orm import declarative_base
from geoalchemy2 import Geometry

DATABASE_URL = os.getenv('DATABASE_URL')

Base = declarative_base()


class Region(Base):
    __tablename__ = 'regions_ingest'
    id = Column(Integer, primary_key=True)
    name = Column(Text, index=True)
    data = Column(Text)


class RegionGeom(Base):
    __tablename__ = 'regions'
    id = Column(Integer, primary_key=True)
    name = Column(Text, unique=True, nullable=False)
    geom = Column(Geometry('POLYGON', srid=4326))


engine = None
SessionLocal = None

def init_engine():
    global engine, SessionLocal
    if not DATABASE_URL:
        return
    engine = create_engine(DATABASE_URL, echo=False)
    SessionLocal = scoped_session(sessionmaker(bind=engine))


def get_session():
    if SessionLocal is None:
        init_engine()
    return SessionLocal()


def create_tables():
    if engine is None:
        init_engine()
    if engine is None:
        raise RuntimeError('DATABASE_URL not configured')
    Base.metadata.create_all(bind=engine)
