# ruff: noqa: F401
# TODO отрефакторить, убрать __init__, использовать прямые импорты
from .admin_api import router as admin_router
from .auth_api import router as auth_router
from .brand_api import router as brand_router
from .card_api import router as card_router
from .card_photo_api import router as card_photo_router
from .card_share_api import router as card_share_router
from .cf_api import router as cf_router
from .duplicate_api import router as duplicate_router
from .export_api import router as export_router
from .holder_api import router as holder_router
from .import_api import router as import_router
from .nearby_api import router as nearby_router
from .password_recovery_api import router as password_recovery_router
from .photo_api import router as photo_router
from .public_api import router as public_router
from .shop_api import links as logo_link_router
from .shop_api import router as shop_router
from .two_factor_api import router as two_factor_router
from .user_api import router as user_router
