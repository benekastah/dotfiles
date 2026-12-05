import importlib.machinery, importlib.util, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
SCRIPT = Path.home() / 'bin/agent-user'
loader = importlib.machinery.SourceFileLoader('agent_user', str(SCRIPT))
spec = importlib.util.spec_from_loader('agent_user', loader); au = importlib.util.module_from_spec(spec); loader.exec_module(au)
AGENT = 'nobody'  # exists everywhere; these tests only set and read ACL entries naming it
@unittest.skipUnless(sys.platform == 'darwin' or shutil.which('setfacl'), 'needs macOS ACLs or setfacl')
class ShareTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
  self.home=Path(self.temp.name).resolve()
  self.code=self.home/'Documents/code'
  for d in ('a/sub','b'): (self.code/d).mkdir(parents=True)
  (self.code/'a/f').write_text('x'); (self.code/'a/sub/g').write_text('y')
 def cli(self,*args,check=True):
  env=dict(os.environ,HOME=str(self.home),AGENT_USER=AGENT)
  return subprocess.run(['python3',str(SCRIPT),*args],env=env,capture_output=True,text=True,check=check)
 def entries(self):
  return {str(p.relative_to(self.home)):au.access(p,AGENT) for p in [self.home,*self.home.rglob('*')] if au.access(p,AGENT)}
 def test_share_list_and_unshare(self):
  self.cli('share',str(self.code/'a')); self.cli('share','--ro',str(self.code/'b'))
  self.assertEqual(f"rw  {self.code/'a'}\nro  {self.code/'b'}\n",self.cli('shares').stdout)
  e=self.entries()
  for d in ('.','Documents','Documents/code'): self.assertEqual('traverse',e[d])
  for p in ('Documents/code/a','Documents/code/a/f','Documents/code/a/sub/g'): self.assertEqual('rw',e[p])
  (self.code/'a/sub/new').write_text('z'); self.assertEqual('rw',au.access(self.code/'a/sub/new',AGENT))
  self.cli('unshare',str(self.code/'a'))
  self.assertEqual(f"ro  {self.code/'b'}\n",self.cli('shares').stdout)
  self.assertEqual('traverse',au.access(self.code,AGENT))
  self.assertFalse([p for p in self.entries() if p.startswith('Documents/code/a')])
  self.cli('unshare',str(self.code/'b'))
  self.assertEqual({},self.entries())
 def test_sharing_a_parent_replaces_inner_shares(self):
  self.cli('share','--ro',str(self.code/'a'))
  self.assertIn(f"Replacing the share {self.code/'a'} (ro)",self.cli('share',str(self.code)).stdout)
  self.assertEqual(f"rw  {self.code}\n",self.cli('shares').stdout)
  self.assertEqual('rw',au.access(self.code/'a/sub/g',AGENT))
  self.cli('unshare',str(self.code)); self.assertEqual({},self.entries())
 def test_exposed_lists_what_everyone_may_read(self):
  self.cli('share',str(self.code/'a'))
  (self.home/'.npmrc').write_text('t'); (self.home/'.npmrc').chmod(0o644)
  (self.home/'private').write_text('p'); (self.home/'private').chmod(0o600)
  (self.home/'.cfg').mkdir(); (self.home/'.cfg').chmod(0o755)
  (self.home/'closed').mkdir(); (self.home/'closed').chmod(0o700)
  (self.code/'b').chmod(0o755)
  self.assertEqual({'.npmrc','.cfg','Documents/code/b'},{str(p.relative_to(self.home)) for p in au.exposed(self.home,AGENT)})
 def test_changing_mode_replaces_entries(self):
  self.cli('share',str(self.code/'a')); self.cli('share','--ro',str(self.code/'a'))
  self.assertEqual('ro',au.access(self.code/'a/sub/g',AGENT))
 def test_refuses_nested_and_outside_home(self):
  self.cli('share',str(self.code/'a'))
  self.assertIn('inside the share',self.cli('share',str(self.code/'a/sub'),check=False).stderr)
  self.assertIn('not shared',self.cli('unshare',str(self.code/'b'),check=False).stderr)
  self.assertIn('inside',self.cli('share',tempfile.gettempdir(),check=False).stderr)
  self.assertIn('inside',self.cli('share',str(self.home),check=False).stderr)
class RunTest(unittest.TestCase):
 def test_env_file(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'env'; f.write_text('# keys\n\nA=1\nexport B="two words"\nC=\'x=y\'\n')
   self.assertEqual({'A':'1','B':'two words','C':'x=y'},au.read_env_file(f))
   self.assertEqual({},au.read_env_file(Path(d)/'missing'))
   f.write_text('not a pair\n')
   with self.assertRaises(SystemExit): au.read_env_file(f)
 def test_values_stay_out_of_argv(self):
  cmd=au.run_command('agent','/h/agent','/h/me',{'SECRET':'hunter2'},['claude','-c'])
  self.assertNotIn('hunter2',' '.join(cmd))
  self.assertIn('SECRET',[a for a in cmd if a.startswith('--preserve-env=')][0].split('=')[1].split(','))
  self.assertEqual(['claude','-c'],cmd[-2:]); self.assertIn('SSH_AUTH_SOCK',cmd)
if __name__=='__main__': unittest.main()
