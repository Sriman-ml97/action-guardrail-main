import pytest
from policies.policy_loader import PolicyLoader


class TestPolicyLoader:
    def test_loads_policies(self):
        policies = PolicyLoader.load("policies/policies.yaml")
        assert len(policies) > 0

    def test_policies_have_required_attributes(self):
        policies = PolicyLoader.load("policies/policies.yaml")
        for p in policies:
            assert p.id is not None
            assert p.tool is not None
            assert p.condition is not None
            assert p.action is not None

    def test_known_policies_exist(self):
        policies = PolicyLoader.load("policies/policies.yaml")
        policy_ids = [p.id for p in policies]
        assert "delete_limit" in policy_ids
        assert "external_email" in policy_ids
        assert "confidential_read" in policy_ids

    def test_policy_tools_are_valid(self):
        policies = PolicyLoader.load("policies/policies.yaml")
        valid_tools = {"database.delete", "email.send", "filesystem.read"}
        for p in policies:
            assert p.tool in valid_tools
