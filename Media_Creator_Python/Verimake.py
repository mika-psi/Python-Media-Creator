import subprocess as sp
import pathlib as pl
import os
from typing import TYPE_CHECKING
from pathlib import Path
import re
import requests
from urllib.parse import urljoin
import json

def question(prompt, retries=4, error='not supported'):
    while True:
        reply=input(prompt).strip().lower()
        if reply in {'fedora', 'Arch_Linux', 'arch', 'debian'}:
            return True, reply
        retries = retries -1
        if retries<0:
            raise ValueError('invalid user response')
        print('error')
success, os_name = question('Choose your Distro:\nfedora\nArch_Linux\nDebian ')
if success:
    print('You chose:', os_name)


def question1(prompt, retries=4, error='not supported'):
    while True:
        reply1=input(prompt).strip().lower()
        if reply1 in {'1','2','3','4','5','6'}:
            return True, reply1
        retries = retries -1
        if retries<0:
            raise ValueError('invalid user response')
        print('error')
flavor=None        
if os_name=='fedora':
    number,flavor=question1('Choose your flavor:\n1.Workstation\n2.KDE\n3.Silverblue(Atomic)\n4.Kinoite(atomic)')
    
def q2(prompt, retries=4, error='please type y/yes or n/no'):
    while True:
        reply=input(prompt)
        if reply in {'y', 'yes'}:
            return True,reply
        if reply in {'n', 'no'}:
            return True,reply
        retries = retries -1
        if retries<0:
            raise ValueError('invalid user response')
        print('error')

def lsblk():
    try:
        lsblk_result = sp.run(['lsblk','--json', '-o', 'NAME,SIZE,RM,TYPE,MOUNTPOINTS'],capture_output= True,text=True,check=True)
        data=json.loads(lsblk_result.stdout)
        return data.get('blockdevices', [])
    except sp.CalledProcessError as lsblk_error:
        print('Error executing lsblk:', lsblk_error)
        return []
devices=lsblk()

filtered_devices=[row for row in devices if row.get('rm') in ['True', '1', 1]]
def write():
    usb_name=None
    while True:

        for index,item in enumerate(filtered_devices, start=1):
            print(json.dumps(item,indent=2))
            user_reply=input('is this your chosen USB?').strip().lower()
            if user_reply in ['yes', 'y']:
                usb_name=item.get('name')
                break
        if usb_name is not None:
            break
        print('no USB was chosen, let\'s try again')

    if input('Are you sure you would like to proceed? All data on the selected removable disk will be destroyed. Enter y to continue or n to abort.') in ['y', 'yes']:

        print(f'writing to /dev/{usb_name}...')   
        try:
            iso=list(Path(".").glob("*.iso"))
            if iso:
                iso_file=iso[0]
                command=['dd', f'if={iso_file}', f'of=/dev/{usb_name}', 'bs=4M', 'status=progress', 'conv=fsync']
                print(f'Found file: {iso_file.name}')
                sp.run(['sudo']+command,check=True)
                print('Write succesful, you can now close this window.')
            else:
                print('The required iso was not found')
        except sp.CalledProcessError as write_error:
            print(f'dd failed with exit code {write_error}')
        return True
    else:
        print('Aborting process...')


user_agreed,response=q2('By default the files are downloaded to ~/Downloads, do you wish to change the directory?')

base = Path.cwd().resolve()

safe = base / "/home/user/Python/testing"
if response in {'y', 'yes'}:
    dir=input('please enter your desired directory:').lower()
    target= (base / dir).resolve()
    if base not in target.parents and target !=base:
        raise PermissionError("Access denied")
    else:
        if target.is_dir():
            os.chdir(target)
            print(f'you are now in: {pl.Path.cwd()}')
        else:
            print('directory does not exist')
else:
    if safe.is_dir():
        os.chdir(safe)
    else:
        print('failed')
sp.run(['mkdir', 'writer'])
current_directory=Path.cwd()
final_path=(current_directory / 'writer').resolve()
if final_path.is_dir():
    os.chdir(final_path)
    print('new folder "writer" created, entering this directory now..')

LATEST_VERSION=None
if os_name=='fedora':
    if flavor in {'1','2','3','4'}:
        menu_map = {
        '1': 'Workstation',
        '2': 'KDE',
        '3': 'Silverblue',
        '4': 'Kinoite'
        }
        chosen_flavor=menu_map[flavor]
        BASE_URL="https://dl.fedoraproject.org/pub/fedora/linux/releases"
        response_fedora_version = requests.get(BASE_URL, allow_redirects=True)
        response_fedora_version.raise_for_status()  # Ensures the request succeeded
        html_content=response_fedora_version.text
        matches = re.findall(r'[0-9]{2}/', response_fedora_version.text)
        numbers = [int(match.replace('/', '')) for match in matches]
        if numbers:
            LATEST_VERSION = max(numbers)
            print(f"Latest Version: {LATEST_VERSION}")
        else:
            print("No version matches found.")

        latest_fedora_url='https://dl.fedoraproject.org/pub/fedora/linux/releases/'+str(LATEST_VERSION)+'/'+chosen_flavor+'/x86_64/iso/'
        response_fedora=requests.get(latest_fedora_url,allow_redirects=True)
        response_fedora.raise_for_status()
        html=response_fedora.text
        href_pattern = r'href=["\'](.*?)["\']'
        raw_fedora_links = re.findall(href_pattern, html, re.IGNORECASE)
        fedora_links = [
            urljoin(latest_fedora_url, f_link) 
            for f_link in raw_fedora_links 
            if not f_link.startswith('?')   # Removes the column sorting filters
            and not f_link.endswith('/') 
            and not f_link.endswith('.iso')
        ]
        print("--- Found Links ---")
        for f in fedora_links:
            print(f)
        confirmation_fedora=input('Please verify the links. If you have verified the authenticity of the links, enter y to proceed or n to abort.\n If you notice a domain that doesn\'nt belong to fedoraproject.org, the page has been comrpomised, please abort.')
        if confirmation_fedora in ['y', 'yes']:
            try:
                for f in fedora_links:
                    sp.run(['curl', '-O', 'https://fedoraproject.org/fedora.gpg'], check=True)
                    sp.run(['curl', '-O', f])
            except sp.CalledProcessError as fedora_url_error:
                    print(f'process failed with exit code:{fedora_url_error.returncode}')
                
            try:
                if Path("fedora.gpg").is_file():
                    print("importing gpg file")
                    sp.run(['gpg', '--import', 'fedora.gpg'],capture_output=True,check=True)
                else: 
                    print('The required signature file wasn\'nt found, please try running the script again')

            except sp.CalledProcessError as fedora_import_error:
                print(f'Import failed with error code {fedora_import_error.returncode}')
            try:
                fedora_hash_files=list(Path(".").glob("*-CHECKSUM"))
                fedora_iso_file=list(Path('.').glob('*.iso'))
                if fedora_hash_files:
                    fedora_hash=fedora_hash_files[0]
                    print(f'Found file: {fedora_hash.name}')
                    verify_fedora_gpg_result=sp.run(['gpg', '--verify', str(fedora_hash.name)],check=True,capture_output=True,text=True)
                    verify_fedora_gpg=verify_fedora_gpg_result.stderr
                    print(verify_fedora_gpg)
                    verify_fedora_hash_result=sp.run(['sha256sum', '-c', '--ignore-missing', str(fedora_hash.name)],check=True,capture_output=True,text=True)
                    verify_fedora_hash=verify_fedora_hash_result.stdout
                    print(verify_fedora_hash)


                    if f'Good signature from "Fedora ({LATEST_VERSION}) <fedora-{LATEST_VERSION}-primary@fedoraproject.org>"' in verify_fedora_gpg:
                        print('The signature has been verified.')
                    
                    if f'{fedora_iso_file}: OK' in verify_fedora_hash:
                        print('The hashes have been verified.')
                        write_output=write()

            except sp.CalledProcessError as fedora_error:
                print('The verification and write process has failed')
        else:
            print('Aborting process...')
elif os_name in ['arch','Arch_Linux']:
    try:
        arch_files=list(Path('.').glob('*archlinux-x86_64.iso'))
        arch_hash_files=list(Path('.').glob("*sha256sums.txt"))
        if not arch_files:
            sp.run(['curl', '-O', 'https://geo.mirror.pkgbuild.com/iso/latest/archlinux-x86_64.iso.sig'], check=True)
            sp.run(['curl', '-O', 'https://geo.mirror.pkgbuild.com/iso/latest/archlinux-x86_64.iso'],check=True)
            sp.run(['curl', '-O', 'https://geo.mirror.pkgbuild.com/iso/latest/sha256sums.txt'],check=True)
    except sp.CalledProcessError as e:
        if e.returncode==1:
            print('failed')
        else:
            print('process aborted, try again')
    try:
        sp.run(['gpg', '--keyserver', 'hkps://keyserver.ubuntu.com',  '--recv-keys', '3E80CA1A8B89F69CBA57D98A76A5EF9054449A5C'])

    except sp.CalledProcessError as E:
        if E.returncode == 1:
            print('retrying')
        else:
            print('aborted')
    try:
        arch_files=list(Path('.').glob('*archlinux-x86_64.iso'))
        arch_hash_files=list(Path('.').glob("*sha256sums.txt"))
        if arch_files:
            arch_iso=arch_files[0]
            arch_hash=arch_hash_files[0]
            print(f'Found file: {arch_iso.name}')
            verify_arch_gpg_result=sp.run(['gpg', '--verify', 'archlinux-x86_64.iso.sig', str(arch_iso.name)],check=True,capture_output=True,text=True)
            verify_arch_gpg=verify_arch_gpg_result.stderr
            print(verify_arch_gpg)
            verify_arch_hash_result=sp.run(['sha256sum', '-c', '--ignore-missing', str(arch_hash.name)],check=True,capture_output=True,text=True)
            verify_arch_hash=verify_arch_hash_result.stdout
            print(verify_arch_hash)
            if 'Good signature from "Pierre Schmitz <pierre@archlinux.org>"' in verify_arch_gpg:
                    print('The signature has been verified.')
                    
            if 'archlinux-x86_64.iso: OK' in verify_arch_hash:
                print('The hashes have been verified.')
                write_output=write()
                

            else:
                    print('signature verification failed, aborting process')

    except sp.CalledProcessError as r:
        print(f'error:{r}')
elif os_name=='debian':
    debian_url='https://cdimage.debian.org/debian-cd/current/amd64/iso-cd/'
    response_debian=requests.get(debian_url,allow_redirects=True)
    response_debian.raise_for_status()
    debian_text=response_debian.text
    debian_href_pattern = r'href=["\'](.*?)["\']'
    raw_debian_links = re.findall(debian_href_pattern, debian_text, re.IGNORECASE)
    debian_links = {
        urljoin(debian_url, d_link) 
        for d_link in raw_debian_links 
        if not d_link.startswith('?')   # Removes the column sorting filters
        and not d_link.endswith('/') 
        and 'edu' not in d_link
        and 'mac' not in d_link
        and 'wiki' not in d_link
        and '512' not in d_link
        and 'faq' not in d_link
        and 'verify' not in d_link
        and 'layout' not in d_link
        and 'iso' not in d_link
    }
    print("--- Found Links ---")
    for d in debian_links:
        print(d)
    confirmation_debian=input('Please verify the links. If you have verified the authenticity of the links, enter y to proceed or n to abort. If you notice a domain that doesn\'nt belong to debian.org, the page has been comrpomised, please abort.')
    if confirmation_debian=='y':
        try:
            for d in debian_links:
                sp.run(['curl', '-O', d])
        except sp.CalledProcessError as e:
                if e.returncode==1:
                    print('failed')
                else:
                    print('process aborted, try again')
        try:
            sp.run(['gpg', '--keyserver', 'keyring.debian.org', '--recv-keys', 'DF9B9C49EAA9298432589D76DA87E80D6294BE9B'],check=True)
        except sp.CalledProcessError as err:
            print('failed')  

        try:
            debian_hash_file=list(Path(".").glob("*SHA256SUMS"))
            debian_iso_file=list(Path('.').glob('*.iso'))

            if debian_hash_file:
                debian_hash=debian_hash_file[0]
                print(f'Found file: {debian_hash.name}')
                verify_debian_gpg_result=sp.run(['gpg', '--verify', 'SHA256SUMS.sign', str(debian_hash.name)],check=True,capture_output=True,text=True)
                verify_debian_gpg=verify_debian_gpg_result.stderr
                print(verify_debian_gpg)
                verify_debian_hash_result=sp.run(['sha256sum', '-c', '--ignore-missing', str(debian_hash.name)],check=True,capture_output=True,text=True)
                verify_debian_hash=verify_debian_hash_result.stdout
                print(verify_debian_hash)
                
                if 'Good signature from "Debian CD signing key <debian-cd@lists.debian.org>' in verify_debian_gpg:
                    print('the signature has been verified')
                if f'{debian_iso_file}: OK' in verify_debian_hash:
                        print('The hashes have been verified.')
                        write_output=write()
                else:
                    print('signature verification failed, aborting process')
               
            else:
                print("couldn't find signature file")
        except sp.CalledProcessError as r:
                print('failed')