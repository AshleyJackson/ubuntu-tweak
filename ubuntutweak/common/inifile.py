"""
Base Class for DesktopEntry, IconTheme and IconData
"""

import os.path
import codecs

class IniFile:
    filename = ''

    def __init__(self, filename=None):
        self.content = dict()
        if filename:
            self.parse(filename)

    def parse(self, filename):
        # for performance reasons
        content = self.content

        if not os.path.isfile(filename):
            return

        # parse file
        try:
            with open(filename, encoding='utf-8') as config_file:
                lines = config_file.readlines()
        except OSError:
            return

        for line in lines:
            line = line.strip()
            # empty line
            if not line:
                continue
            # comment
            elif line[0] == '#':
                continue
            # key
            else:
                index = line.find("=")
                key = line[0:index].strip()
                value = line[index+1:].strip()
                if self.hasKey(key):
                    continue
                else:
                    content[key] = value

        self.filename = filename

    def get(self, key):
        if key not in list(self.content.keys()):
            self.set(key, "")
        return self.content[key]

    def write(self, filename = None):
        if not filename and not self.filename:
            return

        if filename:
            self.filename = filename
        else:
            filename = self.filename

        if not os.path.isdir(os.path.dirname(filename)):
            os.makedirs(os.path.dirname(filename))

        fp = codecs.open(filename, 'w')
        for (key, value) in list(self.content.items()):
            fp.write("%s=%s\n" % (key, value))
        fp.write("\n")

    def set(self, key, value):
        self.content[key] = value

    def removeKey(self, key):
        for (name, value) in list(self.content.items()):
            if key == name:
                del self.content[name]

    def hasKey(self, key):
        if key in self.content:
            return True
        else:
            return False

    def getFileName(self):
        return self.filename
