DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

DOCAPI_PATH="$DIR/source/api"

for FILE in "$DOCAPI_PATH"/*; do
    if [ -d "${FILE}" ]; then
        if [ "${FILE}" != "${DOCAPI_PATH}/generated" ]; then
            for entry in "${FILE}"/*; do
                if [ "${entry}" != "${FILE}/generated" ]; then
                    sphinx-autogen "${entry}"
                fi
            done
        fi
    fi
done

cd "$DOCAPI_PATH"
sphinx-autogen *.rst
