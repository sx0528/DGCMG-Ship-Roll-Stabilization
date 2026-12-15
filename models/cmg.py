"""CMG 模型公开入口。

实现仍集中在 ``models/dgcmg.py``；本模块保留 ``models/cmg.py`` 这一交付路径，
方便外部脚本按 ``from models.cmg import DualFrameCMG, CMGParameters`` 使用。
"""
from .dgcmg import CMGParameters, DualFrameCMG

__all__ = ["CMGParameters", "DualFrameCMG"]
