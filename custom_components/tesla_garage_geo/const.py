"""Constants for Tesla Garage Geo."""

DOMAIN = "tesla_garage_geo"

CONF_SOURCE = "source"
CONF_GPS_ENTITY = "gps_entity"
CONF_COVER_ENTITY = "cover_entity"
CONF_HOME_LAT = "home_lat"
CONF_HOME_LON = "home_lon"
CONF_RADIUS = "radius"
CONF_OPEN_DELAY = "open_delay"
CONF_CLOSE_DELAY = "close_delay"
CONF_OPEN_RADIUS = "open_radius"
CONF_CLOSE_RADIUS = "close_radius"
CONF_TIME_START = "time_start"
CONF_TIME_END = "time_end"
CONF_REQUIRE_MOVING = "require_moving"
CONF_AUTO_CONTROL = "auto_control"

# Safety / Detection
CONF_CAMERA_ENTITY = "camera_entity"
CONF_BLOCKING_SENSOR = "blocking_sensor"
CONF_SNAPSHOT_ON_CLOSE = "snapshot_on_close"
CONF_DETECTION_ENDPOINT = "detection_endpoint"
CONF_DETECTION_THRESHOLD = "detection_threshold"
CONF_REQUIRE_ALL_CLEAR = "require_all_clear"

# Active Learning
CONF_ACTIVE_LEARNING = "active_learning"
CONF_UNCERTAIN_LOW = "uncertain_low"
CONF_UNCERTAIN_HIGH = "uncertain_high"

# Future: License plate
CONF_LICENSE_PLATE_ENTITY = "license_plate_entity"
CONF_ALLOWED_PLATES = "allowed_plates"

SOURCE_TESLALOGGER = "teslalogger"
SOURCE_TESSIE = "tessie"
SOURCE_DEVICE_TRACKER = "device_tracker"

DEFAULT_RADIUS = 30
DEFAULT_OPEN_DELAY = 5
DEFAULT_CLOSE_DELAY = 10
DEFAULT_DETECTION_THRESHOLD = 0.6
DEFAULT_UNCERTAIN_LOW = 0.35
DEFAULT_UNCERTAIN_HIGH = 0.75
