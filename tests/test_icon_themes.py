import os
import tempfile
import unittest
from unittest.mock import patch

from ubuntutweak.utils import theme


class TestIconThemeDiscovery(unittest.TestCase):
    def test_keeps_icon_themes_that_also_include_cursor_themes(self):
        with tempfile.TemporaryDirectory() as icons_dir:
            yaru = os.path.join(icons_dir, 'Yaru')
            os.makedirs(os.path.join(yaru, 'cursors'))
            with open(os.path.join(yaru, 'index.theme'), 'w') as index_file:
                index_file.write('[Icon Theme]\nName=Yaru\nDirectories=16x16/apps\n')

            icon_only = os.path.join(icons_dir, 'IconOnly')
            os.mkdir(icon_only)
            with open(os.path.join(icon_only, 'index.theme'), 'w') as index_file:
                index_file.write('[Icon Theme]\nName=IconOnly\n')

            cursor_only = os.path.join(icons_dir, 'CursorOnly')
            os.makedirs(os.path.join(cursor_only, 'cursors'))
            candidates = (yaru, icon_only, cursor_only)

            def find_themes(directories, is_icon_theme):
                return [
                    os.path.basename(path)
                    for path in candidates
                    if is_icon_theme(path)
                ]

            with patch.object(theme, 'walk_directories',
                              side_effect=find_themes):
                self.assertEqual(
                    ['IconOnly', 'Yaru'],
                    theme.get_valid_icon_themes())
