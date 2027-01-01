PRAGMA foreign_keys = ON;

-- protocol surface (study/net_messages.csv)
CREATE TABLE IF NOT EXISTS message (
    name          TEXT PRIMARY KEY,
    direction     TEXT NOT NULL CHECK (direction IN ('C2SName', 'S2CName')),
    defined_in    TEXT,
    handler_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS message_handler (
    message TEXT NOT NULL REFERENCES message(name) ON DELETE CASCADE,
    asset   TEXT NOT NULL,
    PRIMARY KEY (message, asset)
);
CREATE INDEX IF NOT EXISTS idx_message_direction ON message(direction);
CREATE INDEX IF NOT EXISTS idx_message_handlers ON message(handler_count DESC);

-- event surface (study/events.csv)
CREATE TABLE IF NOT EXISTS event (
    name        TEXT PRIMARY KEY,
    dispatchers INTEGER NOT NULL DEFAULT 0,
    listeners   INTEGER NOT NULL DEFAULT 0,
    readers     INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS event_file (
    event TEXT NOT NULL REFERENCES event(name) ON DELETE CASCADE,
    role  TEXT NOT NULL CHECK (role IN ('dispatch', 'listen')),
    asset TEXT NOT NULL,
    PRIMARY KEY (event, role, asset)
);
CREATE INDEX IF NOT EXISTS idx_event_listeners ON event(listeners DESC);

-- config surface (study/config_map.csv)
CREATE TABLE IF NOT EXISTS config_table (
    name         TEXT PRIMARY KEY,
    manager      TEXT NOT NULL,
    module_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS config_module (
    config TEXT NOT NULL REFERENCES config_table(name) ON DELETE CASCADE,
    module TEXT NOT NULL,
    PRIMARY KEY (config, module)
);
CREATE INDEX IF NOT EXISTS idx_config_manager ON config_table(manager);

-- code surface
CREATE TABLE IF NOT EXISTS lua_class (
    name  TEXT PRIMARY KEY,
    base  TEXT,
    asset TEXT
);
CREATE TABLE IF NOT EXISTS csharp_type (
    namespace TEXT NOT NULL DEFAULT '',
    name      TEXT NOT NULL,
    methods   INTEGER NOT NULL DEFAULT 0,
    fields    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (namespace, name)
);
CREATE TABLE IF NOT EXISTS image (
    name       TEXT PRIMARY KEY,
    type_start INTEGER,
    type_count INTEGER
);

-- views that answer the questions we actually asked while studying
CREATE VIEW IF NOT EXISTS v_message_family AS
SELECT substr(name, instr(name, '.') + 1,
              instr(substr(name, instr(name, '.') + 1), '_') - 1) AS family,
       direction,
       COUNT(*)           AS messages,
       SUM(handler_count) AS handlers
FROM message
GROUP BY family, direction;

CREATE VIEW IF NOT EXISTS v_config_reach AS
SELECT manager, COUNT(*) AS tables, SUM(module_count) AS module_links
FROM config_table
GROUP BY manager
ORDER BY module_links DESC;
