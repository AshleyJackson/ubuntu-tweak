import os
import logging

from gi.repository import Gio

from ubuntutweak.settings.common import Schema

log = logging.getLogger('GSetting')


class GSettingUnavailable(Exception):
    """Raised when a GSettings schema or key is not installed."""


class GSettingSchemaUnavailable(GSettingUnavailable):
    """Raised when a setting's GSettings schema is not installed."""


class GSettingKeyUnavailable(GSettingUnavailable):
    """Raised when a GSettings key is not defined by its schema."""


class GSetting(object):

    @classmethod
    def _lookup_schema(cls, schema_id):
        schema_source = Gio.SettingsSchemaSource.get_default()
        if schema_source is None:
            return None
        return schema_source.lookup(schema_id, True)

    @classmethod
    def is_available(cls, key):
        if not isinstance(key, str):
            return False

        schema_id, separator, key_name = key.rpartition('.')
        if not separator or not key_name:
            return False

        schema = cls._lookup_schema(schema_id)
        return schema is not None and key_name in schema.list_keys()

    def __init__(self, key=None, default=None, type=None):
        if not isinstance(key, str):
            raise GSettingKeyUnavailable(
                'A GSettings key must be provided as a string')

        parts = key.split('.')
        self.schema_id, self.key = '.'.join(parts[:-1]), parts[-1]
        schema = self._lookup_schema(self.schema_id)

        if schema is None:
            raise GSettingSchemaUnavailable(
                'Settings schema "%s" is not installed' % self.schema_id)
        if self.key not in schema.list_keys():
            raise GSettingKeyUnavailable(
                'Settings key "%s" is not installed in schema "%s"' %
                (self.key, self.schema_id))

        self.type = type
        self.default = default
        if default is not None:
            self.schema_default = default
        else:
            self.schema_default = Schema.load_schema(self.schema_id, self.key)
        log.debug("Got the schema_default: %s for key: %s.%s" % \
                  (self.schema_default, self.schema_id, self.key))

        self.settings = Gio.Settings.new(self.schema_id)

        if default and self.get_value() == None:
            self.set_value(default)

    def get_value(self):
        try:
            return self.settings[self.key]
        except KeyError as e:
            log.error(e)

            if self.type == int:
                return 0
            elif self.type == float:
                return 0.0
            elif self.type == bool:
                return False
            elif self.type == str:
                return ''
            else:
                return None

    def set_value(self, value):
        log.debug("The the value for type: %s and value: %s" % (self.type, value))
        try:
            if self.type == str:
                self.settings.set_string(self.key, str(value))
            elif self.type == int:
                self.settings.set_int(self.key, int(value))
            elif self.type == float:
                self.settings.set_double(self.key, value)
            else:
                self.settings[self.key] = value
        except KeyError as e:
            log.error(e)

    def connect_notify(self, func, data=None):
        self.settings.connect("changed::%s" % self.key, func, data)

    def unset(self):
        self.settings.reset(self.key)

    def get_schema_value(self):
        if self.schema_default is not None:
            return self.schema_default
        else:
            raise NotImplemented
