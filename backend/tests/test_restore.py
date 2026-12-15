import hashlib,json,sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from scripts.verify_restore import restore
class RestoreTests(unittest.TestCase):
    def test_isolated_restore_and_checksum_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);db=root/'original.db';con=sqlite3.connect(db);con.execute('CREATE TABLE example(id INTEGER PRIMARY KEY)');con.execute('INSERT INTO example VALUES(1)');con.commit();con.close()
            data=db.read_bytes();name='data/app/fetalmetrics.db';archive=root/'backup.zip'
            def make(digest):
                with zipfile.ZipFile(archive,'w') as z:
                    z.writestr(name,data);z.writestr('backup_manifest.json',json.dumps({'files':[{'path':name,'bytes':len(data),'sha256':digest}]}))
            make(hashlib.sha256(data).hexdigest());self.assertEqual(restore(archive,root/'recovered'),1);self.assertEqual((root/'recovered'/name).read_bytes(),data)
            with self.assertRaises(ValueError):restore(archive,root/'recovered')
            make('0'*64)
            with self.assertRaises(ValueError):restore(archive,root/'bad')
            self.assertFalse((root/'bad').exists())
