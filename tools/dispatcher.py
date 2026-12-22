from tools.registry import get_tool



class ToolDispatcher:


    @staticmethod
    def dispatch(action):


        tool = get_tool(
            action.tool
        )


        if tool is None:

            return {
                "status":"error",
                "message":
                f"Tool {action.tool} not found"
            }


        result = tool(
            **action.parameters
        )


        return result