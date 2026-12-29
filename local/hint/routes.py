"""What the hint shows, scenario by scenario, in speed run order.

A step is done when any one of its conditions is true. A condition is (kind, number).
Room scripts, item flags and locks come from the game's own files.
"""

# script event set, item taken (stages 1-4), item not carried, locked door opened,
# item carried, item taken (factory and lab), stage number reached, flag group 3 set.
EVENT, ITEM, GONE, DOOR, HAVE, LATE, STAGE, FLAG3 = range(8)
SEWERS, FACTORY, LAB = (STAGE, 3), (STAGE, 4), (STAGE, 5)    # past an area: its steps are done
ANY = 1                                                      # also shown while playing the partner


NEVER = 255                                                  # a need with no way out


def need(item, unless=(NEVER, 0)):
    """Warn when this item is not carried, until the unless condition is true."""
    return (item, unless)


def step(done, picture, first, second, or1=None, or2=None, flags=0, needs=()):
    return (done, or1 or done, or2 or or1 or done, picture, flags, first, second, tuple(needs))


# What the warning line says for each item.
BRING = {
    0x2F: 'LIGHTER', 0x32: 'RED HANDLE', 0x33: 'RED JEWEL',
    0x36: '3 STONES', 0x37: '3 STONES', 0x3A: '3 STONES',
    0x3B: '4 PLUGS', 0x3C: '4 PLUGS', 0x3D: '4 PLUGS', 0x3E: '4 PLUGS',
    0x3F: 'BOX KEY', 0x40: 'DETONATOR', 0x41: 'EXPLOSIVE', 0x43: 'CRANK',
    0x47: 'UNICORN', 0x48: 'EAGLE', 0x49: 'WOLF MEDAL', 0x4A: 'COG',
    0x51: 'VACCINE', 0x54: '2 PLUGS', 0x55: '2 PLUGS',
    0x58: 'CABIN KEY', 0x59: 'SPADE KEY', 0x5B: 'HEART KEY', 0x5C: 'CLUB KEY',
    0x5D: 'LIFT KEY', 0x5E: 'PANEL KEY', 0x5F: 'POWER KEY', 0x60: 'MO DISK',
    0x61: 'LAB CARD', 0x62: 'MASTER KEY', 0x63: 'TRAIN KEY',
}

# Only these items get a line on the clock's line: the ones the user finds a nuisance to carry.
# amber = needed and not carried. Green = carried and not needed: for now, or ever again.
WARN_ITEMS = {0x2F, 0x33, 0x43, 0x4A, 0x5C, 0x61}
BOX_FOR_NOW = {0x2F: 'BOX LIGHT', 0x33: 'BOX JEWEL', 0x43: 'BOX CRANK'}
FINISHED = {0x2F: 'BOX LIGHT'}                # the game itself removes a key or card after its last use
FAR = 4                                       # steps ahead before it is worth boxing

# Keys for a locked door on the way (found from the game's door records): not needed once
# that door has been opened.
CABIN_DOOR = need(0x58, (DOOR, 10))
SPADE_DOOR = need(0x59, (DOOR, 5))
CLUB_COG, CLUB_AUTOPSY, CLUB_WATCHMAN = need(0x5C, (DOOR, 12)), need(0x5C, (DOOR, 14)), need(0x5C, (DOOR, 19))
CARD_DOOR, CARD_MOTH = need(0x61, (DOOR, 21)), need(0x61, (DOOR, 23))
TRAIN_DOOR = need(0x63, (DOOR, 26))
# What goes into a puzzle: not needed once the game has marked it as placed.
LIGHTER = need(0x2F)                                         # Claire only, Leon always has it
HANDLE = need(0x32)
JEWELS = need(0x33, (EVENT, 43))
GEAR = (need(0x4A, (EVENT, 76)), need(0x43, (EVENT, 76)))
PLUGS = tuple(need(item, (FLAG3, n)) for item, n in ((0x3B, 101), (0x3C, 102), (0x3D, 103), (0x3E, 104)))
STONES = (need(0x3A, (FLAG3, 2)), need(0x36, (FLAG3, 3)), need(0x37, (FLAG3, 4)))
MEDALS = (need(0x48, (EVENT, 116)), need(0x49, (EVENT, 117)))
CHARGE = (need(0x41, (HAVE, 0x42)), need(0x40, (HAVE, 0x42)))     # or already put together
JOINT_PLUGS = (need(0x54, (EVENT, 136)), need(0x55, (EVENT, 136)))


CLAIRE_A = (
    # done when      picture  first line               second line
    step((EVENT, 7),   0x35, 'GET BLUE CARD KEY',     'MARVINS OFFICE 1F',    SEWERS),
    step((GONE, 0x35), 0x35, 'USE BLUE CARD KEY',     'MAIN HALL COMPUTER',   SEWERS),
    step((ITEM, 32),   0x33, 'GET RED JEWEL',         'STATUE ROOM 2F',       SEWERS),
    step((ITEM, 104),  0x47, 'GET UNICORN MEDAL',     'STARS OFFICE 2F',      SEWERS),
    step((ITEM, 103),  0x09, 'TAKE GRENADE GUN',      'STARS OFFICE 2F',      SEWERS),
    step((ITEM, 93),   0x59, 'USE MEDAL GET KEY',     'MAIN HALL STATUE',     SEWERS, needs=[need(0x47)]),
    step((ITEM, 188),  0x43, 'GET THE CRANK',         'FILE ROOM 1F',         SEWERS, needs=[SPADE_DOOR]),
    step((DOOR, 9),    0x59, 'USE SPADE KEY',         'STARS HALLWAY 2F',     SEWERS, needs=[need(0x59)]),
    step((ITEM, 8),    0x32, 'GET VALVE HANDLE',      'CABIN BELOW THE CRASH', SEWERS),
    step((EVENT, 0),   0x32, 'PUT OUT THE FIRE',      'WRECKAGE OUTSIDE',     SEWERS, needs=[HANDLE]),
    step((ITEM, 97),   0x5A, 'GET DIAMOND KEY',       'ROOM BY THE FIRE 2F',  SEWERS),
    step((ITEM, 39),   0x2F, 'GET THE LIGHTER',       'CHIEFS WAITING ROOM 2F', SEWERS),
    step((ITEM, 31),   0x33, 'LIGHT IT FOR JEWEL',    'FIREPLACE ROOM 1F',    SEWERS, needs=[LIGHTER]),
    step((ITEM, 73),   0x41, 'GET THE EXPLOSIVE',     'DIAMOND KEY DOOR',     SEWERS),
    step((ITEM, 113),  0x40, 'GET DETONATOR',         'MARVINS OFFICE 1F',    SEWERS),
    step((EVENT, 87),  0x42, 'COMBINE AND BLOW UP',   'THE WRECKAGE 2F',      SEWERS, needs=CHARGE),
    step((ITEM, 12),   0x5B, 'GET THE HEART KEY',     'CHIEFS OFFICE 2F',     SEWERS),
    step((DOOR, 4),    0x5B, 'USE HEART KEY',         'GO TO THE BASEMENT',   (ITEM, 119), SEWERS, needs=[need(0x5B)]),
    step((ITEM, 119),  0x5C, 'SHERRY GETS CLUB KEY',  'BLOCK PUZZLE',         (ITEM, 124), SEWERS, ANY),
    step((DOOR, 19),   0x5C, 'USE KEY WATCHMAN',      'NIGHT WATCHMAN ROOM',  (ITEM, 108), SEWERS, needs=[CLUB_WATCHMAN]),
    step((DOOR, 14),   0x5C, 'USE KEY MORGUE',        'AUTOPSY ROOM B1',      (ITEM, 108), SEWERS, needs=[CLUB_AUTOPSY]),
    step((ITEM, 79),   0x1A, 'GET ACID ROUNDS',       'CLUB KEY ROOMS',       (ITEM, 56), SEWERS),
    step((ITEM, 56),   0x3A, 'GET YELLOW STONE',      'INTERROGATION ROOM',   SEWERS),
    step((ITEM, 108),  0x4A, 'LIGHTER TAPS 12 13 11', 'GET COG VIDEO ROOM',   SEWERS, needs=[CLUB_COG, LIGHTER]),
    step((ITEM, 55),   0x39, 'CRANK AND COG',         'GEAR ROOM 3F',         SEWERS, needs=GEAR),
    step((ITEM, 21),   0x36, 'SHELF PUZZLE',          'LIBRARY 2F',           SEWERS),
    step((ITEM, 96),   0x38, 'PLACE BOTH JEWELS',     'ROOM BY THE FIRE 2F',  SEWERS, needs=[JEWELS]),
    step((FLAG3, 8),   0x37, 'STONES THEN THE BOSS',  'CHIEFS OFFICE 2F',     SEWERS, needs=STONES),
    step((ITEM, 45),   0x49, 'TAKE SHERRY ALONG',     'GET MEDAL IN THE VENT', (ITEM, 182), FACTORY),
    step((HAVE, 0x32), 0x32, 'TAKE VALVE HANDLE',     'FROM THE ITEM BOX',    (EVENT, 51), FACTORY),
    step((EVENT, 51),  0x32, 'LOWER THE BRIDGE',      'THEN RAISE IT',        (EVENT, 156), FACTORY, needs=[HANDLE]),
    step((EVENT, 156), 0x09, 'DROP THE CANISTER',     'SHOOT THE ALLIGATOR',  (ITEM, 182), FACTORY),
    step((ITEM, 182),  0x49, 'GET WOLF MEDAL',        'BY SHERRY',            (EVENT, 118), FACTORY),
    step((ITEM, 184),  0x48, 'GET EAGLE MEDAL',       'ACROSS THE BRIDGE',    (EVENT, 118), FACTORY),
    step((EVENT, 118), 0x48, 'PLACE BOTH MEDALS',     'THEN RIDE THE TRAM',   FACTORY, needs=MEDALS),
    step((LATE, 18),   0x3F, 'GET WEAPON BOX KEY',    'FRONT LEFT AFTER TRAM', LAB),
    step((LATE, 23),   0x5D, 'GET THE LIFT KEY',      'LIFT PILOT ROOM',      (LATE, 9), LAB),
    step((EVENT, 101), 0x5D, 'START THE LIFT',        'USE THE LIFT KEY',     (EVENT, 98), LAB, needs=[need(0x5D)]),
    step((STAGE, 5),   0x09, 'FIRE ROUNDS ON BIRKIN', 'THEN BACK TO THE LIFT'),
    step((LATE, 61),   0x4D, 'GET THE FUSE CASE',     'LAB EAST AREA',        (LATE, 24), (LATE, 43)),
    step((LATE, 24),   0x4C, 'GET THE MAIN FUSE',     'USE THE FUSE CASE',    (LATE, 43)),
    step((GONE, 0x4C), 0x4C, 'USE THE MAIN FUSE',     'POWER PANEL',          (LATE, 43)),
    step((LATE, 43),   0x61, 'GET LAB KEY CARD',      'P4 LAB WEST AREA',     (LATE, 14)),
    step((DOOR, 23),   0x61, 'USE CARD IN MOTH',      'MOTH ROOM',            (EVENT, 149), needs=[CARD_MOTH]),
    step((LATE, 14),   0x60, 'GET THE MO DISK',       'VAM ROOM',             (EVENT, 149), needs=[CARD_DOOR]),
    step((LATE, 17),   0x51, 'GET BASE VACCINE',      'CART ON VAM MACHINE',  (LATE, 44)),
    step((EVENT, 149), 0x60, 'CHECK THE MO DISK',     'BY THE P4 LAB',        (LATE, 44), needs=[need(0x60), CARD_MOTH]),
    step((LATE, 44),   0x4E, 'MAKE THE VACCINE',      'P4 LAB PUZZLE', needs=[need(0x51, (EVENT, 157))]),
    step((STAGE, 8),   0x09, 'BEAT BIRKIN',           'THEN REACH THE TRAIN'),
)

LEON_A = (
    step((EVENT, 7),   0x35, 'GET BLUE CARD KEY',     'MARVINS OFFICE 1F',    SEWERS),
    step((GONE, 0x35), 0x35, 'USE BLUE CARD KEY',     'MAIN HALL COMPUTER',   SEWERS),
    step((ITEM, 31),   0x33, 'LIGHT THE FIREPLACE',   'BRIEFING ROOM 1F',     SEWERS),
    step((ITEM, 32),   0x33, 'GET RED JEWEL',         'STATUE ROOM 2F',       SEWERS),
    step((ITEM, 104),  0x47, 'GET UNICORN MEDAL',     'STARS OFFICE 2F',      SEWERS),
    step((ITEM, 103),  0x07, 'TAKE THE SHOTGUN',      'STARS OFFICE 2F',      SEWERS),
    step((ITEM, 93),   0x59, 'USE MEDAL GET KEY',     'MAIN HALL STATUE',     SEWERS, needs=[need(0x47)]),
    step((ITEM, 188),  0x43, 'GET THE CRANK',         'FILE ROOM 1F',         SEWERS, needs=[SPADE_DOOR]),
    step((DOOR, 9),    0x59, 'USE SPADE KEY',         'STARS HALLWAY 2F',     SEWERS, needs=[need(0x59)]),
    step((ITEM, 8),    0x32, 'GET VALVE HANDLE',      'CABIN BELOW THE CRASH', SEWERS),
    step((EVENT, 0),   0x32, 'PUT OUT THE FIRE',      'WRECKAGE OUTSIDE',     SEWERS, needs=[HANDLE]),
    step((ITEM, 95),   0x3E, 'PLACE BOTH JEWELS',     'ROOM BY THE FIRE 2F',  SEWERS, needs=[JEWELS]),
    step((ITEM, 97),   0x5A, 'GET DIAMOND KEY',       'ROOM BY THE FIRE 2F',  SEWERS),
    step((ITEM, 113),  0x5B, 'GET THE HEART KEY',     'DIAMOND KEY DOOR 1F',  SEWERS),
    step((DOOR, 4),    0x5B, 'USE HEART KEY',         'GO TO THE BASEMENT',   (ITEM, 118), SEWERS, needs=[need(0x5B)]),
    step((ITEM, 118),  0x4B, 'GET MANHOLE OPENER',    'JAIL CELLS B1',        SEWERS),
    step((ITEM, 119),  0x5C, 'ADA GETS CLUB KEY',     'BLOCK PUZZLE',         (ITEM, 124), SEWERS, ANY),
    step((ITEM, 85),   0x05, 'GET THE MAGNUM',        'NIGHT WATCHMAN ROOM',  SEWERS, needs=[CLUB_WATCHMAN]),
    step((DOOR, 14),   0x5C, 'USE KEY MORGUE',        'AUTOPSY ROOM B1',      (ITEM, 108), SEWERS, needs=[CLUB_AUTOPSY]),
    step((ITEM, 56),   0x3C, 'GET ROOK PLUG',         'INTERROGATION ROOM',   SEWERS),
    step((ITEM, 108),  0x4A, 'LIGHTER TAPS 12 13 11', 'GET COG VIDEO ROOM',   SEWERS, needs=[CLUB_COG]),
    step((ITEM, 21),   0x3B, 'SHELF PUZZLE',          'LIBRARY 2F',           SEWERS),
    step((ITEM, 55),   0x3D, 'CRANK AND COG',         'GEAR ROOM 3F',         SEWERS, needs=GEAR),
    step((FLAG3, 104), 0x3D, 'PLACE THE 4 PLUGS',     'GENERATOR ROOM B1',    SEWERS, needs=PLUGS),
    step((HAVE, 0x32), 0x32, 'TAKE VALVE HANDLE',     'FROM THE ITEM BOX',    (EVENT, 51), FACTORY),
    step((EVENT, 51),  0x32, 'LOWER THE BRIDGE',      'THEN RAISE IT',        (EVENT, 156), FACTORY, needs=[HANDLE]),
    step((EVENT, 156), 0x07, 'DROP THE CANISTER',     'SHOOT THE ALLIGATOR',  (ITEM, 184), FACTORY),
    step((ITEM, 184),  0x48, 'GET EAGLE MEDAL',       'ACROSS THE BRIDGE',    (EVENT, 118), FACTORY),
    step((ITEM, 190),  0x49, 'GET WOLF MEDAL',        'LEDGE BY THE BODIES',  (EVENT, 118), FACTORY),
    step((EVENT, 118), 0x48, 'PLACE BOTH MEDALS',     'THEN RIDE THE TRAM',   FACTORY, needs=MEDALS),
    step((LATE, 18),   0x3F, 'GET WEAPON BOX KEY',    'STATION AFTER TRAM',   LAB),
    step((LATE, 21),   0x22, 'GET SHOTGUN PARTS',     'BODY AT THE DEAD END', (LATE, 23), (LATE, 9)),
    step((LATE, 23),   0x5E, 'TAKE THE CONTROL KEY',  'FRONT OF ENGINE CAR',  (LATE, 9), LAB),
    step((EVENT, 101), 0x5E, 'START THE PLATFORM',    'PANEL BY THE STAIRS',  (EVENT, 98), LAB, needs=[need(0x5E)]),
    step((STAGE, 5),   0x05, 'BEAT BIRKIN',           'ON THE PLATFORM'),
    step((LATE, 61),   0x4D, 'GET THE FUSE CASE',     'LAB EAST AREA',        (LATE, 24), (LATE, 43)),
    step((LATE, 24),   0x4C, 'GET THE MAIN FUSE',     'USE THE FUSE CASE',    (LATE, 43)),
    step((GONE, 0x4C), 0x4C, 'USE THE MAIN FUSE',     'POWER PANEL',          (LATE, 43)),
    step((LATE, 41),   0x21, 'OPEN THE WEAPON BOX',   'LOCKER IN MAIN LAB',   (LATE, 43), needs=[need(0x3F, (EVENT, 159))]),
    step((LATE, 43),   0x61, 'GET LAB KEY CARD',      'MAIN LAB',             (LATE, 14)),
    step((DOOR, 23),   0x61, 'USE CARD IN MOTH',      'MOTH ROOM',            (EVENT, 149), needs=[CARD_MOTH]),
    step((LATE, 14),   0x60, 'GET THE MO DISK',       'AUTOPSY LAB',          (EVENT, 149), needs=[CARD_DOOR]),
    step((EVENT, 149), 0x60, 'USE THE MO DISK',       'BLINKING MONITOR', needs=[need(0x60), CARD_MOTH]),
    step((STAGE, 8),   0x05, 'BEAT BIRKIN',           'THEN REACH THE TRAIN'),
)

LEON_B = (
    step((ITEM, 4),    0x58, 'GET THE CABIN KEY',     'SHED IN THE YARD',     SEWERS),
    step((ITEM, 82),   0x32, 'GET VALVE HANDLE',      'ROOM DOWNSTAIRS 1F',   SEWERS, needs=[CABIN_DOOR]),
    step((EVENT, 0),   0x32, 'PUT OUT THE FIRE',      'HELICOPTER WRECK',     SEWERS, needs=[HANDLE]),
    step((ITEM, 98),   0x35, 'GET BLUE CARD KEY',     'ROOM BY THE CRASH 2F', SEWERS),
    step((GONE, 0x35), 0x35, 'USE BLUE CARD KEY',     'MAIN HALL COMPUTER',   SEWERS),
    step((ITEM, 152),  0x07, 'TAKE THE SHOTGUN',      'MAIN HALL 1F',         SEWERS),
    step((ITEM, 31),   0x33, 'LIGHT THE FIREPLACE',   'BRIEFING ROOM 1F',     SEWERS),
    step((ITEM, 32),   0x33, 'GET RED JEWEL',         'STATUE ROOM 2F',       SEWERS),
    step((ITEM, 103),  0x05, 'GET THE MAGNUM',        'STARS OFFICE 2F',      SEWERS),
    step((ITEM, 30),   0x5A, 'GET DIAMOND KEY',       'BY THE STARS OFFICE',  SEWERS),
    step((ITEM, 113),  0x5B, 'GET THE HEART KEY',     'DIAMOND KEY DOOR 1F',  SEWERS),
    step((DOOR, 4),    0x5B, 'USE HEART KEY',         'GO TO THE BASEMENT',   (ITEM, 118), SEWERS, needs=[need(0x5B)]),
    step((ITEM, 118),  0x4B, 'GET MANHOLE OPENER',    'JAIL CELLS B1',        SEWERS),
    step((ITEM, 119),  0x5C, 'ADA GETS CLUB KEY',     'BLOCK PUZZLE',         (ITEM, 124), SEWERS, ANY),
    step((DOOR, 19),   0x5C, 'USE KEY WATCHMAN',      'NIGHT WATCHMAN ROOM',  (ITEM, 108), SEWERS, needs=[CLUB_WATCHMAN]),
    step((DOOR, 14),   0x5C, 'USE KEY MORGUE',        'AUTOPSY ROOM B1',      (ITEM, 108), SEWERS, needs=[CLUB_AUTOPSY]),
    step((ITEM, 108),  0x4A, 'LIGHTER TAPS 12 13 11', 'GET COG VIDEO ROOM',   SEWERS, needs=[CLUB_COG]),
    step((ITEM, 56),   0x3C, 'GET ROOK PLUG',         'INTERROGATION ROOM',   SEWERS),
    step((ITEM, 95),   0x3E, 'PLACE BOTH JEWELS',     'ROOM BY THE FIRE 2F',  SEWERS, needs=[JEWELS]),
    step((ITEM, 106),  0x43, 'GET THE CRANK',         'PAST THE CHIEF 2F',    SEWERS),
    step((ITEM, 21),   0x3B, 'SHELF PUZZLE',          'LIBRARY 2F',           SEWERS),
    step((ITEM, 55),   0x3D, 'CRANK AND COG',         'GEAR ROOM 3F',         SEWERS, needs=GEAR),
    step((FLAG3, 104), 0x3D, 'FIGHT THEN PLUG ALL 4', 'GENERATOR ROOM B1',    SEWERS, needs=PLUGS),
    step((HAVE, 0x32), 0x32, 'TAKE VALVE HANDLE',     'FROM THE ITEM BOX',    (EVENT, 51), FACTORY),
    step((EVENT, 51),  0x32, 'LOWER THE BRIDGE',      'THEN RAISE IT',        (EVENT, 156), FACTORY, needs=[HANDLE]),
    step((EVENT, 156), 0x07, 'PASS THE ALLIGATOR',    'CANISTER IF ALIVE',    (ITEM, 184), FACTORY),
    step((ITEM, 190),  0x49, 'GET WOLF MEDAL',        'DUMPING AREA',         (EVENT, 118), FACTORY),
    step((ITEM, 184),  0x48, 'GET EAGLE MEDAL',       'ACROSS THE BRIDGE',    (EVENT, 118), FACTORY),
    step((EVENT, 118), 0x48, 'PLACE BOTH MEDALS',     'THEN RIDE THE TRAM',   FACTORY, needs=MEDALS),
    step((LATE, 18),   0x3F, 'GET WEAPON BOX KEY',    'STATION AFTER TRAM',   LAB),
    step((LATE, 21),   0x22, 'GET SHOTGUN PARTS',     'IN THE FACTORY HALL',  (LATE, 9), LAB),
    step((LATE, 9),    0x5E, 'GET THE PANEL KEY',     'DOWN THE SMALL LIFT',  LAB),
    step((EVENT, 101), 0x5E, 'USE THE PANEL KEY',     'BACK BY THE SAFE ROOM', (EVENT, 98), LAB, needs=[need(0x5E)]),
    step((STAGE, 5),   0x05, 'BEAT BIRKIN',           'OUTSIDE THE LIFT'),
    step((LATE, 61),   0x4D, 'GET THE FUSE CASE',     'LAB EAST AREA',        (LATE, 24), (LATE, 43)),
    step((LATE, 24),   0x4C, 'GET THE MAIN FUSE',     'USE THE FUSE CASE',    (LATE, 43)),
    step((GONE, 0x4C), 0x4C, 'USE THE MAIN FUSE',     'POWER PANEL',          (LATE, 43)),
    step((LATE, 43),   0x5F, 'GET POWER ROOM KEY',    'BIRKINS LAB',          (DOOR, 22)),
    step((LATE, 41),   0x21, 'OPEN THE WEAPON BOX',   'LOCKER IN BIRKIN LAB', (DOOR, 22), needs=[need(0x3F, (EVENT, 159))]),
    step((DOOR, 22),   0x5F, 'USE POWER ROOM KEY',    'UPPER POWER ROOM',     (LATE, 20), needs=[need(0x5F)]),
    step((LATE, 20),   0x62, 'GET THE MASTER KEY',    'FROM ADA'),
    step((DOOR, 24),   0x62, 'GO PICK UP SHERRY',     'SECURITY OFFICE',      (LATE, 79), needs=[need(0x62)]),
    step((LATE, 79),   0x63, 'GET THE PLATFORM KEY',  'BACK OF THE TRAIN'),
    step((DOOR, 26),   0x63, 'USE THE PLATFORM KEY',  'ON THE TRAIN',         (LATE, 34), (LATE, 39), needs=[need(0x63)]),
    step((LATE, 34),   0x54, 'GET JOINT PLUG 1 OF 2', 'PAST THE TRAIN DOOR',  (LATE, 40), needs=[TRAIN_DOOR]),
    step((LATE, 39),   0x55, 'GET JOINT PLUG 2 OF 2', 'PAST THE TRAIN DOOR',  (LATE, 40)),
    step((LATE, 40),   0x11, 'PLUG BOTH BEAT T103',   'TAKE THE ROCKET GUN', needs=JOINT_PLUGS),
    step((STAGE, 9),   0x11, 'START THE TRAIN',       'THEN BEAT BIRKIN'),
)

CLAIRE_B = (
    step((ITEM, 4),    0x58, 'GET THE CABIN KEY',     'SHED IN THE YARD',     SEWERS),
    step((ITEM, 82),   0x32, 'GET VALVE HANDLE',      'ROOM DOWNSTAIRS 1F',   SEWERS, needs=[CABIN_DOOR]),
    step((EVENT, 0),   0x32, 'PUT OUT THE FIRE',      'HELICOPTER WRECK',     SEWERS, needs=[HANDLE]),
    step((ITEM, 98),   0x35, 'GET BLUE CARD KEY',     'ROOM BY THE CRASH 2F', SEWERS),
    step((ITEM, 17),   0x47, 'GET UNICORN MEDAL',     'MAIN HALL BALCONY 2F', SEWERS),
    step((GONE, 0x35), 0x35, 'USE BLUE CARD KEY',     'MAIN HALL COMPUTER',   SEWERS),
    step((ITEM, 93),   0x59, 'USE MEDAL GET KEY',     'MAIN HALL STATUE',     SEWERS, needs=[need(0x47)]),
    step((ITEM, 152),  0x09, 'TAKE GRENADE GUN',      'MAIN HALL 1F',         SEWERS),
    step((ITEM, 39),   0x2F, 'GET THE LIGHTER',       'FILE ROOM 1F',         SEWERS, needs=[SPADE_DOOR]),
    step((ITEM, 31),   0x33, 'LIGHT IT FOR JEWEL',    'BRIEFING ROOM 1F',     SEWERS, needs=[LIGHTER]),
    step((ITEM, 32),   0x33, 'GET RED JEWEL',         'STATUE ROOM 2F',       SEWERS),
    step((ITEM, 104),  0x5A, 'GET DIAMOND KEY',       'STARS OFFICE 2F',      SEWERS),
    step((ITEM, 73),   0x41, 'GET THE EXPLOSIVE',     'DIAMOND KEY DOOR 1F',  SEWERS),
    step((ITEM, 113),  0x40, 'GET DETONATOR',         'WEST OFFICE 1F',       SEWERS),
    step((ITEM, 96),   0x38, 'PLACE BOTH JEWELS',     'ROOM BY THE FIRE 2F',  SEWERS, needs=[JEWELS]),
    step((EVENT, 87),  0x42, 'COMBINE AND BLOW UP',   'THE WRECKAGE 2F',      SEWERS, needs=CHARGE),
    step((ITEM, 12),   0x5B, 'GET THE HEART KEY',     'CHIEFS OFFICE 2F',     SEWERS),
    step((DOOR, 4),    0x5B, 'USE HEART KEY',         'GO TO THE BASEMENT',   (ITEM, 119), SEWERS, needs=[need(0x5B)]),
    step((ITEM, 119),  0x5C, 'SHERRY GETS CLUB KEY',  'BLOCK PUZZLE',         (ITEM, 124), SEWERS, ANY),
    step((DOOR, 19),   0x5C, 'USE KEY WATCHMAN',      'NIGHT WATCHMAN ROOM',  (ITEM, 108), SEWERS, needs=[CLUB_WATCHMAN]),
    step((DOOR, 14),   0x5C, 'USE KEY MORGUE',        'AUTOPSY ROOM B1',      (ITEM, 108), SEWERS, needs=[CLUB_AUTOPSY]),
    step((ITEM, 29),   0x43, 'GET THE CRANK',         'DOG KENNEL B1',        SEWERS),
    step((ITEM, 56),   0x3A, 'GET YELLOW STONE',      'INTERROGATION ROOM',   SEWERS),
    step((ITEM, 108),  0x4A, 'LIGHTER TAPS 12 13 11', 'GET COG VIDEO ROOM',   SEWERS, needs=[CLUB_COG, LIGHTER]),
    step((ITEM, 21),   0x36, 'SHELF PUZZLE',          'LIBRARY 2F',           SEWERS),
    step((ITEM, 55),   0x39, 'CRANK AND COG',         'GEAR ROOM 3F',         SEWERS, needs=GEAR),
    step((FLAG3, 8),   0x37, 'STONES THEN THE BOSS',  'CHIEFS OFFICE 2F',     SEWERS, needs=STONES),
    step((HAVE, 0x32), 0x32, 'TAKE VALVE HANDLE',     'FROM THE ITEM BOX',    (EVENT, 51), FACTORY),
    step((ITEM, 190),  0x49, 'GET WOLF MEDAL',        'BY THE DEAD BODIES',   (EVENT, 118), FACTORY),
    step((EVENT, 51),  0x32, 'LOWER THE BRIDGE',      'THEN RAISE IT',        (EVENT, 156), FACTORY, needs=[HANDLE]),
    step((EVENT, 156), 0x09, 'PASS THE ALLIGATOR',    'CANISTER IF ALIVE',    (ITEM, 184), FACTORY),
    step((ITEM, 184),  0x48, 'GET EAGLE MEDAL',       'ACROSS THE BRIDGE',    (EVENT, 118), FACTORY),
    step((EVENT, 118), 0x48, 'PLACE BOTH MEDALS',     'THEN RIDE THE TRAM',   FACTORY, needs=MEDALS),
    step((LATE, 18),   0x3F, 'GET WEAPON BOX KEY',    'STATION AFTER TRAM',   LAB),
    step((LATE, 9),    0x5E, 'GET THE PANEL KEY',     'DOWN THE SMALL LIFT',  LAB),
    step((EVENT, 101), 0x5E, 'USE THE PANEL KEY',     'BACK BY THE SAFE ROOM', (EVENT, 98), LAB, needs=[need(0x5E)]),
    step((STAGE, 5),   0x09, 'BEAT BIRKIN',           'USE FLAME ROUNDS'),
    step((LATE, 61),   0x4D, 'GET THE FUSE CASE',     'LAB EAST AREA',        (LATE, 24), (LATE, 43)),
    step((LATE, 24),   0x4C, 'GET THE MAIN FUSE',     'USE THE FUSE CASE',    (LATE, 43)),
    step((GONE, 0x4C), 0x4C, 'USE THE MAIN FUSE',     'POWER PANEL',          (LATE, 43)),
    step((LATE, 43),   0x5F, 'GET POWER ROOM KEY',    'BIRKINS LAB',          (DOOR, 22)),
    step((DOOR, 22),   0x5F, 'USE POWER ROOM KEY',    'GO SAVE SHERRY',       (LATE, 29), needs=[need(0x5F)]),
    step((LATE, 29),   0x62, 'GET THE MASTER KEY',    'FROM ANNETTE'),
    step((LATE, 79),   0x63, 'GET THE PLATFORM KEY',  'BACK OF THE TRAIN'),
    step((DOOR, 26),   0x63, 'USE THE PLATFORM KEY',  'ON THE TRAIN',         (LATE, 34), (LATE, 39), needs=[need(0x63)]),
    step((LATE, 34),   0x54, 'GET JOINT PLUG 1 OF 2', 'PAST THE TRAIN DOOR',  (LATE, 40), needs=[TRAIN_DOOR]),
    step((LATE, 39),   0x55, 'GET JOINT PLUG 2 OF 2', 'PAST THE TRAIN DOOR',  (LATE, 40)),
    step((LATE, 40),   0x11, 'PLUG BOTH BEAT T103',   'TAKE THE ROCKET GUN', needs=JOINT_PLUGS),
    step((STAGE, 9),   0x11, 'START THE TRAIN',       'THEN BEAT BIRKIN'),
)

# program name -> (first scenario, second scenario), each as (steps, 1 for Claire / 0 for Leon).
# Disc 1 is Leon's and holds both of his runs; disc 2 is Claire's.
ROUTES = {'SLUS-00421': ((LEON_A, 0), (LEON_B, 0)),
          'SLUS-00592': ((CLAIRE_A, 1), (CLAIRE_B, 1))}
