from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _pre_dispatch(cls, rule, args):
        routing = rule.endpoint.routing

        cors_origin = routing.get("cors")
        request_origin = request.httprequest.headers.get("Origin")

        if cors_origin and request_origin == cors_origin:
            request.future_response.headers.set(
                "Access-Control-Allow-Credentials",
                "true",
            )

        return super()._pre_dispatch(rule, args)