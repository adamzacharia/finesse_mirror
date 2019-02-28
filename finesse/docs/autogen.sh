DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

DOCAPI_PATH="$DIR/source/api"

for FILE in "$DOCAPI_PATH"/*; do
    if [ -d "${FILE}" ]; then
        if [ "${FILE}" != "${DOCAPI_PATH}/generated" ]; then
            if [ -d "${FILE}" ]; then
                if [ "${FILE}" != "${DOCAPI_PATH}/generated" ]; then
                    cd "${FILE}"
                    sphinx-autogen *.rst
                fi
            fi
            else
                cd "${FILE}"
                sphinx-autogen *.rst
        fi
    fi
done

cd "$DOCAPI_PATH"
sphinx-autogen *.rst
