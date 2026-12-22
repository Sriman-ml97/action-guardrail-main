from tools.database import (
    database_read,
    database_delete
)

from tools.filesystem import (
    read_file,
    delete_file
)

from tools.email import (
    send_email
)


# Central tool registry
# Tool name -> Function mapping

TOOL_REGISTRY = {

    "database.read": database_read,

    "database.delete": database_delete,

    "filesystem.read": read_file,

    "filesystem.delete": delete_file,

    "email.send": send_email

}



def get_tool(tool_name):

    return TOOL_REGISTRY.get(tool_name)