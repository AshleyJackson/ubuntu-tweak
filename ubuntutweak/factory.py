# Ubuntu Tweak - Ubuntu Configuration Tool
#
# Copyright (C) 2007-2011 Tualatrix Chou <tualatrix@gmail.com>
#
# Ubuntu Tweak is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# Ubuntu Tweak is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Ubuntu Tweak; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301, USA

import logging

from gi.repository import Gtk

from ubuntutweak.gui.dialogs import *
from ubuntutweak.gui.widgets import *
from ubuntutweak.gui.containers import *
from ubuntutweak.common.debug import run_traceback
from ubuntutweak.settings.compizsettings import (
    CompizPlugin, CompizUnavailable)
from ubuntutweak.settings.gsettings import (
    GSetting,
    GSettingSchemaUnavailable,
    GSettingKeyUnavailable,
)

log = logging.getLogger('factory')

def on_reset_button_clicked(widget, reset_target):
    if hasattr(reset_target, 'reset'):
        log.debug("Reset value to %s by %s" % \
                  (widget.get_default_value(), reset_target))
        reset_target.reset()
    else:
        log.debug("No reset function to call for: %s" % reset_target)


class WidgetFactory:
    composite_capable = ('SpinButton', 'Entry', 'ComboBox',
                         'Scale', 'FontButton', 'ColorButton', 'Switch')

    @classmethod
    def create(cls, widget, **kwargs):
        if kwargs.get('backend') == 'gsettings' and not \
                GSetting.is_available(kwargs.get('key')):
            log.debug('GSettings key is unavailable, skipping widget: %s' %
                      kwargs.get('key'))
            if widget in cls.composite_capable and 'label' in kwargs:
                if kwargs.get('enable_reset'):
                    return [None, None, None]
                return [None, None]
            if kwargs.get('enable_reset'):
                return (None, None)
            return None

        if widget in cls.composite_capable and 'label' in kwargs:
            return getattr(cls, 'do_composite_create')(widget, **kwargs)
        else:
            return getattr(cls, 'do_create')(widget, **kwargs)

    @classmethod
    def do_composite_create(cls, widget, **kwargs):
        label = Gtk.Label(label=kwargs.pop('label'))
        signal_dict = kwargs.pop('signal_dict', None)
        reverse = kwargs.get('reverse', False)

        enable_reset = 'enable_reset' in kwargs
        if enable_reset:
            enable_reset = kwargs.pop('enable_reset')

        if kwargs.get('backend') == 'compiz':
            plugin_name, separator, setting_name = kwargs.get(
                'key', '').partition('.')
            if not separator or not CompizPlugin.is_available(
                    plugin_name, setting_name):
                log.debug('Compiz setting is unavailable, skipping widget: %s' %
                          kwargs.get('key'))
                if enable_reset:
                    return [None, None, None]
                else:
                    return [None, None]

        try:
            new_widget = globals().get(widget)(**kwargs)
        except (CompizUnavailable, GSettingSchemaUnavailable,
                GSettingKeyUnavailable) as e:
            log.debug('Optional setting is unavailable, skipping widget: %s' % e)
            if enable_reset:
                return [None, None, None]
            else:
                return [None, None]
        except Exception as e:
            log.error(run_traceback('error', text_only=True))

            if enable_reset:
                return [None, None, None]
            else:
                return [None, None]

        if signal_dict:
            for signal, method in list(signal_dict.items()):
                new_widget.connect(signal, method)

        if enable_reset:
            try:
                reset_button = ResetButton(new_widget.get_setting(),
                                           reverse=reverse)
                reset_button.connect('clicked', on_reset_button_clicked, new_widget)
            except Exception as e:
                log.error(run_traceback('error', text_only=True))
                reset_button = None
            finally:
                return label, new_widget, reset_button

        return label, new_widget

    @classmethod
    def do_create(cls, widget, **kwargs):
        signal_dict = kwargs.pop('signal_dict', None)
        blank_label = kwargs.pop('blank_label', None)
        reverse = kwargs.get('reverse', False)

        enable_reset = 'enable_reset' in kwargs
        if enable_reset:
            kwargs.pop('enable_reset')

        try:
            new_widget = globals().get(widget)(**kwargs)
        except (CompizUnavailable, GSettingSchemaUnavailable,
                GSettingKeyUnavailable) as e:
            log.debug('Optional setting is unavailable, skipping widget: %s' % e)
            if enable_reset:
                return (None, None)
            return None

        if signal_dict:
            for signal, method in list(signal_dict.items()):
                new_widget.connect(signal, method)

        if enable_reset:
            try:
                reset_button = ResetButton(new_widget.get_setting(),
                                           reverse=reverse)
                reset_button.connect('clicked', on_reset_button_clicked, new_widget)

                if blank_label:
                    return Gtk.Label(), new_widget, reset_button
                else:
                    return new_widget, reset_button
            except Exception as e:
                log.error(run_traceback('error', text_only=True))

        if blank_label:
            return Gtk.Label(), new_widget
        else:
            return new_widget
