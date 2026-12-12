import shutil
import subprocess
import unittest
from unittest.mock import patch

with patch("logging.basicConfig"), patch("threading.Thread.start"):
    from scripts import pmranger


class ServiceTableTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "requires Node.js to run dashboard JavaScript")
    def test_groups_services_by_hostname_in_sorted_order(self):
        with pmranger.app.test_request_context("/shares"):
            html = pmranger.render_template_string(pmranger.HTML_TEMPLATE)
        script = html.split("<script>", 1)[1].split("</script>", 1)[0]
        # Keep page-load callbacks dormant and supply only the DOM used by the table.
        setup = """
            const assert = require('node:assert/strict');
            const tbody = {innerHTML: ''};
            const document = {
                addEventListener() {},
                getElementById(id) {
                    return id === 'webServicesTableBody' ? tbody : {addEventListener() {}};
                },
                createElement() {
                    return {set textContent(value) { this.innerHTML = value; }};
                }
            };
        """
        check = """
            function service(hostname, name) {
                return {hostname, name, host: hostname + '.test', port: 443,
                        protocol: 'https', source: 'fixture', url: '#'};
            }
            webServicesCache = [
                service('docs', 'Manual'), service('constructor', 'Build'),
                service('alpha', 'Home'), service('constructor', 'Artifacts')
            ];
            updateWebServicesTable();
            const names = [...tbody.innerHTML.matchAll(/<strong>(.*?)<[/]strong>/g)];
            assert.deepEqual(names.map(m => m[1]), ['Home', 'Build', 'Artifacts', 'Manual']);
        """
        subprocess.run(["node", "-"], input=setup + script + check, encoding="utf-8", check=True)
