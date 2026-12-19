# Harchiver Pro

A file manager and archiver in Python. Black, blue and orange. MIT licensed.

## Run
    pip install -r requirements.txt
    python main.py

## Layout
    main.py               entry point
    harchiver/core.py     file operations, no UI: copy, move, trash, undo, archives,
                          duplicates, bulk rename
    harchiver/theme.py    colors and the style sheet
    harchiver/window.py   frameless window, title-bar tabs, sidebar, status bar
    harchiver/views.py    icon grid and details list, context menu
    harchiver/icons.py    folder and file icons drawn in code
    harchiver/workers.py  background thread for slow jobs
    harchiver/toolbar.py  toolbar buttons and menus
    harchiver/actions.py  copy, paste, delete, rename, archive, undo logic
    harchiver/panel.py    quick actions, details and preview side panel
    harchiver/archives.py browse inside archives, recent archives page
    harchiver/recent.py   remembers recently used archives
    harchiver/settings.py saves tabs and window size between sessions
    tests/test_core.py    unit tests for the core module
    harchiver/nav.py      per-tab history, address and search bars, This PC page

## Roadmap
    1 core module            done
    2 window shell           done
    3 navigation and drives  done
    4 file views (grid, list)  done
    5 toolbar actions with progress and undo  done
    6 side panel and preview  done
    7 archive tools  done
    8 settings, tests, packaging, drag and drop  done

## Run the tests
    python -m unittest discover -s tests -v

## Build a single executable
    pip install pyinstaller
    pyinstaller --noconfirm --windowed --name "Harchiver Pro" main.py

## Drag and drop
Drag files onto a folder, onto empty space in a list, or onto a tab. They move; hold Ctrl to copy.
