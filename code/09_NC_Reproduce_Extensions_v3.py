"""Unpack the checksum-verified extension software and reproduce its numerical results."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SOFTWARE = '04c_NC_Supplementary_Software_3_261202_v3.zip'
ARCHIVES = {
    "03c_NC_Supplementary_Data_3_261202_v3.zip": "a74d1a18d897c78af71bc4c31a630dbe3c0aa13ca1af06ae32cef7924fc1b162",
    "04c_NC_Supplementary_Software_3_261202_v3.zip": "0df731fb95094367a41508162189faa769035d083c60d47055be362d9eeff0f2"
}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--assets',type=Path,default=Path(__file__).resolve().parent,
                   help='Folder containing dated study archives')
    p.add_argument('--out',type=Path,required=True,help='New directory for regenerated CSVs')
    p.add_argument('--plots',action='store_true',help='Also generate new manuscript and supplementary illustrations')
    a=p.parse_args()
    assets=a.assets.resolve()
    for name,expected in ARCHIVES.items():
        archive=assets/name
        if not archive.is_file():p.error('Missing archive: '+str(archive))
        with archive.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=expected:
                p.error('Incorrect archive SHA-256: '+name)
    with TemporaryDirectory(prefix='eligibility-extensions-') as tmp:
        folder=Path(tmp)
        with ZipFile(assets/SOFTWARE) as archive:
            for name in archive.namelist():
                if not (folder/name).resolve().is_relative_to(folder):
                    raise ValueError(f'Unexpected software member: {name}')
            archive.extractall(folder)
        command=[sys.executable,str(folder/'run_extensions.py'),'--assets',str(assets),'--out',str(a.out.resolve())]
        if a.plots:
            command.append('--plots')
        subprocess.run(command,check=True)


if __name__=='__main__':
    main()
