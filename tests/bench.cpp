#include <cassert>
#include <cstdint>
#include <algorithm>
using byte=uint8_t;
#define ISR(x) void x()
int PINB,PCMSK0,PCICR,INPUT,OUTPUT,LOW=0,HIGH=1;
uint32_t t=500;
uint32_t micros(){return 0;}
uint32_t millis(){return t;}
struct {void begin(int){} int read(){return 0;} bool available(){return false;} template<class T> void print(T){} template<class T> void println(T){} }Serial;
int pins[12];
void digitalWrite(int p,int v){pins[p]=v;}
void pinMode(int,int){}
void delayMicroseconds(int){}
int pulseIn(int,int,int){return 580;}
void interrupts(){}
void noInterrupts(){}
int constrain(int v,int a,int b){return std::min(b,std::max(a,v));}
#include "../Scanner/Scanner.ino"
uint32_t u=0;
void tap(byte c){

edge(u+=50000);edge(u+=13500);
uint32_t bits=0xff00UL|(uint32_t(c)<<16)|(uint32_t(byte(~c))<<24);
for(int i=0;i<32;i++)edge(u+=(bits>>i&1)?2250:1125);
assert(availableKey);t+=300;command('?');loop();
}
void tick(int n){
while(n--){t+=10;command('?');loop();}
}
int main(){
setup();command('?');
tap(0x44);assert(!armed&&target==0);
command('A');
// Each jog must complete even after multiple turns worth of commands.
for(int i=0;i<6000;i++){
int before=phase;
command(i<3000?'L':'R');
tick(6);
assert(phase==(before+2)%4&&pos==target);
}
tap(0x44);tick(6);assert(pos==-6);
tap(0x43);tick(6);assert(pos==6);
tap(0x16);assert(homed&&pos==-768);
command('L');assert(target==-768);
tap(0x40);assert(sweep&&target==768);
edge(u+=40000);edge(u+=11250);loop();
assert(sweep);
bool left=false,right=false;
for(int i=0;i<3100;i++){
tick(1);
assert(abs(pos)<=768);
left|=pos==-768;right|=pos==768;
}
assert(left&&right);
command('S');assert(!sweep);
command('P');tap(0x47);assert(!sweep);
// Pair or cancel in place without losing the reference.
int here=pos;
command('K');tap(1);command('S');
assert(keys[0]==0xBB44FF00UL&&homed&&pos==here);
command('K');
for(int i=1;i<=5;i++)tap(i);
assert(!learning&&armed&&homed&&pos==here);
tap(2);tick(6);assert(pos==here+6);
edge(u+=40000);edge(u+=11250);loop();
tick(6);assert(pos==here+12);
command('L');tick(6);assert(pos==here+6);
tap(4);assert(sweep);command('P');assert(!sweep);
command('Z');assert(!sweep&&!homed&&!armed);
command('A');command('V');assert(polarity==-1);
command('H');assert(pos==-768);
command('P');t+=2000;loop();assert(!armed&&!homed&&!online&&!sweep);
for(int i=2;i<=5;i++)assert(!pins[i]);
}
