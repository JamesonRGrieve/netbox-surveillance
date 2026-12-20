# SPDX-License-Identifier: AGPL-3.0-or-later
from netbox.api.routers import NetBoxRouter

from ..urls import SLUGS
from .views import VIEWSETS

app_name = "netbox_surveillance"

router: NetBoxRouter = NetBoxRouter()
for _model, _viewset in VIEWSETS.items():
    router.register(SLUGS[_model._meta.model_name or ""], _viewset)

urlpatterns = router.urls
