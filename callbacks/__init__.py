"""callbacks 包"""
from callbacks.data_loading import register as _reg_data
from callbacks.fitting import register as _reg_fit
from callbacks.interaction import register as _reg_interact
from callbacks.export import register as _reg_export


def register_all():
    _reg_data()
    _reg_fit()
    _reg_interact()
    _reg_export()
