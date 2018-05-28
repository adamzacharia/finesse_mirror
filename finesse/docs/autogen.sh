DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

DOCAPI_PATH="$DIR/source/api"

for FILE in "$DOCAPI_PATH"/*; do
    if [ -d "${FILE}" ]; then
        if [ "${FILE}" != "generated" ]; then
            for entry in "${FILE}"/*; do
                sphinx-autogen "${entry}"
            done
        fi
    fi
done

cd "$DOCAPI_PATH"
sphinx-autogen *.rst
