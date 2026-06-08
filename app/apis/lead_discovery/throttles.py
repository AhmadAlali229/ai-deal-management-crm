from rest_framework.throttling import UserRateThrottle


class LeadDiscoveryRateThrottle(UserRateThrottle):
    scope = "lead_discovery"