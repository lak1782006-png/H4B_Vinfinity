// In containers without interface enumeration, Storybook can still build on loopback.
const os=require('node:os');
try {os.networkInterfaces()} catch(err) {
 if(err.syscall!=='uv_interface_addresses') throw err;
 os.networkInterfaces=()=>({lo:[{address:'127.0.0.1',family:'IPv4',internal:true,netmask:'255.0.0.0',cidr:'127.0.0.1/8',mac:'00:00:00:00:00:00'}]});
 require('node:module').syncBuiltinESMExports();
}
