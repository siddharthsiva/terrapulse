-- Example DB init for TerraPulse
CREATE TABLE IF NOT EXISTS regions (
  id SERIAL PRIMARY KEY,
  name TEXT UNIQUE NOT NULL,
  geom GEOMETRY(Geometry, 4326)
);
