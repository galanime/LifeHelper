ERROR_TAXONOMY = {
    "USER_ERROR": ["invalid_params", "permission_denied", "bad_request"],
    "TOOL_ERROR": ["api_timeout", "rate_limit", "service_unavailable", "tool_execution_failed"],
    "AGENT_ERROR": ["tool_selection_fail", "result_parse_error", "logic_error"],
    "UNKNOWN_ERROR": ["unclassified"],
}


def classify_error(error_code: str) -> str:
    for category, values in ERROR_TAXONOMY.items():
        if error_code in values:
            return category
    return "UNKNOWN_ERROR"
